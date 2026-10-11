"""画面から独立した要求・ジョブ・結果。stdoutから結果を作らない。"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import copy
from dataclasses import dataclass
import glob
import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import uuid

ROOT = Path(__file__).resolve().parents[3]
# This application belongs to this checkout, not to an arbitrary current directory.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from orchestrator import shrink_all as engine

LABELS = {'pdf':'PDF', 'image':'画像', 'excel':'Excel', 'video':'動画'}
STAGES = {'idle':'準備ができたら、入力を選んでください',
          'inspection':'対象と保存先を確認しています', 'preflight':'原本と保存先の安全性を確認しています',
          'pdf':'PDFを処理しています', 'image':'画像を処理しています',
          'excel':'選択したExcelを処理しています', 'video':'動画を処理しています',
          'verification':'原本・完成物・レポートを照合しています', 'done':'今回の処理が終了しました'}


def clean_path(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        value = value[1:-1]
    return value


@dataclass(frozen=True)
class Request:
    input: str
    output: str = ''
    preset: str = 'standard'
    image_format: str = 'jpeg'
    strip_exif: bool = False
    excel: tuple[str, ...] = ()
    remove_audio: bool = False
    video_safe: bool = False
    pdf_preview: bool = False

    def argv(self, *, dry_run=False):
        if not clean_path(self.input):
            raise ValueError('入力フォルダーまたはPDFを選んでください')
        if self.preset not in {'standard','compact'} or self.image_format not in {'jpeg','png','webp'}:
            raise ValueError('用途と画像形式を選び直してください')
        if self.preset != 'compact' and (self.remove_audio or self.video_safe):
            raise ValueError('動画の設定は「動画を含む軽量化」で使えます')
        argv = ['-i', clean_path(self.input), '--preset', self.preset, '--image-format', self.image_format]
        if clean_path(self.output):
            argv += ['-o', clean_path(self.output)]
        for relative in self.excel:
            # Escape glob characters: checking one filename must not authorize its neighbors.
            argv.append('--excel-pattern=' + glob.escape(relative.replace('\\','/')))
        for enabled, flag in [(self.strip_exif,'--image-strip-exif'),
                              (self.remove_audio,'--video-remove-audio'),
                              (self.video_safe,'--video-safe'), (self.pdf_preview,'--pdf-preview'),
                              (dry_run,'--dry-run')]:
            if enabled:
                argv.append(flag)
        return argv


def inspect_request(request: Request):
    plan = engine.plan_run(engine.build_parser().parse_args(request.argv()))
    root = plan['input_dir']
    excel = [] if root.is_file() else engine.collect_files(root, {'.xlsx'})
    return dict(input_dir=str(root), output_dir=str(plan['output_dir']),
        counts={name:len(plan[name + '_files']) for name in LABELS},
        excel=[{'path':p.relative_to(root).as_posix()} for p in excel])


def environment_issues(inspection, request):
    issues = []
    if not shutil.which('uv'):
        issues.append('実行に必要なuvが見つかりません。SEに環境の準備を依頼してください')
    components = []
    counts = inspection['counts']
    if counts['pdf'] or request.pdf_preview:
        components.append(('pdf-shrink','pdf_shrink'))
    if not Path(inspection['input_dir']).is_file():
        components.append(('media-shrink-tool','media_shrink'))
    if counts['excel']:
        components.append(('excel-shrink','excel_shrink'))
    if counts['video']:
        components.append(('video-shrink','video_shrink'))
        for name in ('ffmpeg','ffprobe'):
            if not shutil.which(name):
                issues.append(f'動画に必要な{name}が見つかりません。SEに準備を依頼してください')
    for project, module in components:
        executable = ROOT / project / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        if not executable.is_file():
            issues.append(f'{project}の実行環境がありません。SEに準備を依頼してください')
            continue
        try:
            probe = subprocess.run([str(executable), '-I', '-B', '-c', f'import {module}'],
                capture_output=True, timeout=15,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            if probe.returncode:
                issues.append(f'{project}の環境を読み込めません。SEに確認を依頼してください')
        except (OSError, subprocess.TimeoutExpired):
            issues.append(f'{project}の準備確認ができません。接続と実行環境を確認してください')
    return issues


def local_request_allowed(host, origin, port):
    hosts = {f'127.0.0.1:{port}', f'localhost:{port}'}
    return host in hosts and (origin is None or origin in {'http://' + h for h in hosts})


def present_result(result):
    counts = dict(success=0, protected=0, error=0, unknown=0, planned=0)
    rows = []
    sizes = []
    for component, data in result['components'].items():
        if data.get('count') is None:
            counts['unknown'] += 1
            rows.append(dict(key=component, path=LABELS[component], status='未確認',
                message='今回の原本・完成物・レポートを照合できませんでした', category='unknown'))
            continue
        for row in data.get('rows', []):
            status = row.get('action', row.get('status',''))
            message = row.get('error') or row.get('error_message') or row.get('preservation_reason') or row.get('reason') or ''
            if status == 'ERROR' or status == 'COPIED_ENCODE_FAILED' or row.get('error'):
                category = 'error'
                text = '失敗（復旧コピーあり）' if status == 'COPIED_ENCODE_FAILED' else '失敗'
                if component == 'image' and 'UnidentifiedImageError' in message:
                    message = '画像として読み込めません。元ファイルの形式や破損を確認してください'
            elif status.startswith('DRY_RUN'):
                category, text = 'planned', '検査済み（保護予定）' if 'PRESERVED' in status else '検査済み（完成物なし）'
            elif component=='video' and status=='SKIPPED_COMPLETE' and row.get('reason')!='reused ADOPTED':
                category, text = 'protected', '前回の原本保持コピーを再利用'
            elif status.startswith('ADOPTED') or status in {'CONVERTED','SKIPPED_COMPLETE'}:
                category, text = 'success', '変換済み' if status != 'SKIPPED_COMPLETE' else '前回の完成物を再利用'
            else:
                category, text = 'protected', '原本を保持したコピー'
            counts[category] += 1
            if (category=='success' and isinstance(row.get('output_size'),int)
                    and isinstance(row.get('source_size'),int) and row['output_size']>row['source_size']):
                text+='（容量増加）'
                message='原本より容量が増えています。出力形式と用途を確認してください'
            source = row.get('source_path','')
            if component == 'pdf':
                message = {
                    'drawing': '図形を含むため、原本の見た目を保持しました',
                    'non_table_drawing': '表以外の図形を含むため、原本を保持しました',
                    'explicit_preserve': '指定に従って原本を保持しました',
                    'encrypted': '暗号化されたPDFのため、原本を保持しました',
                    'repaired': '修復が必要な構造のため、原本を保持しました',
                    'no_pages': 'ページがないPDFのため、原本を保持しました',
                    'signed': '署名を含むため、原本を保持しました',
                    'form_or_attachments': 'フォームまたは添付を含むため、原本を保持しました',
                    'page_limit': '処理ページ数の上限を超えるため、原本を保持しました',
                    'optional_content': '切替可能な内容を含むため、原本を保持しました',
                    'preflight_time_limit': '事前検査の時間上限に達したため、原本を保持しました',
                    'annotations': '注釈を含むため、原本を保持しました',
                    'unpermitted_image': '許可されていない画像処理を避け、原本を保持しました',
                    'non_text_paint': '文字以外の描画を含むため、原本を保持しました',
                    'no_scan_image': 'スキャン画像を確認できないため、原本を保持しました',
                    'no_confirmed_text': '処理できる文字を確認できないため、原本を保持しました',
                }.get(message, message)
            rows.append(dict(key=f'{component}:{source}', path=source, status=text,
                             message=message, category=category))
        sizes.append((data.get('orig_size'), data.get('new_size')))
    if result['dry_run']:
        size_text = '完成ファイルは作成していません'
    elif not counts['unknown'] and sizes and all(isinstance(v,int) for pair in sizes for v in pair):
        before = sum(p[0] for p in sizes); after = sum(p[1] for p in sizes)
        size_text = f'{engine.human_size(before)} → {engine.human_size(after)}'
        if before:
            change=abs(before-after)/before*100
            size_text += f'（{change:.1f}%'+('削減）' if after<=before else '増加）')
    else:
        size_text = '容量は未確認です'
    if result['exit_code']:
        headline = '一部失敗、または結果を確認できませんでした'
    elif result['dry_run']:
        headline = '実行前の検査が終わりました'
    elif not rows:
        headline = '処理対象のファイルはありませんでした'
    else:
        headline = '処理が終わりました。完成物を確認してください'
    return dict(counts=counts, rows=rows, size_text=size_text, headline=headline)


class Controller:
    def __init__(self, *, execute=None):
        self.execute = execute or engine.main
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='karufile-gui')
        self.future = None
        self._closed = False
        self._state = dict(busy=False, stage='idle', job_id=None, request=None,
                           inspection=None, result=None, error=None, dry_run=False)
        self._output_identity = None

    def snapshot(self):
        with self._lock:
            return copy.deepcopy(self._state)

    def start(self, request, *, dry_run=False):
        request.argv(dry_run=dry_run)
        with self._lock:
            if self._state['busy'] or self._closed:
                return False
            self._state.update(busy=True, stage='preflight', job_id=uuid.uuid4().hex,
                request=request, inspection=None, result=None, error=None, dry_run=dry_run)
            self._output_identity = None
            try:
                self.future = self._executor.submit(self._work, request, dry_run)
            except RuntimeError:
                self._state.update(busy=False, error='実行を開始できません。画面を起動し直してください')
                return False
        return True

    def _event(self, event):
        with self._lock:
            if event['kind'] == 'stage':
                self._state['stage'] = event['stage']
            elif event['kind'] == 'planned':
                self._state['inspection'] = event
            elif event['kind'] == 'result':
                self._state['result'] = copy.deepcopy(event)

    def _work(self, request, dry_run):
        try:
            code = self.execute(request.argv(dry_run=dry_run), on_event=self._event, prepared=True)
            with self._lock:
                result = self._state['result']
                if result is None or result['exit_code'] != code or result['dry_run'] != dry_run:
                    self._state.update(result=None, error='今回の結果を確認できません。入力・保存先・実行環境を確認してください')
                elif not dry_run and result.get('source_integrity_ok'):
                    path = Path(result['output_dir'])
                    if path.is_dir():
                        stat = path.stat()
                        self._output_identity = (stat.st_dev, stat.st_ino)
        except Exception as exc:
            logging.error('KaruFile GUI job failed: stage=%s type=%s', self.snapshot()['stage'], type(exc).__name__)
            with self._lock:
                self._state.update(result=None, error='実行できませんでした。入力・保存先の接続と実行環境を確認してください')
        finally:
            with self._lock:
                self._state.update(busy=False, stage='done')

    def output_to_open(self):
        with self._lock:
            state=copy.deepcopy(self._state)
            identity=self._output_identity
        result=state['result']
        if state['busy'] or not result or result['dry_run'] or not result.get('source_integrity_ok'):
            return None
        view=present_result(result)
        if not (view['counts']['success'] or view['counts']['protected']):
            return None
        path=Path(result['output_dir'])
        if engine._has_link_component(Path(path.anchor),path) or not path.is_dir():
            return None
        stat=path.stat()
        if (stat.st_dev,stat.st_ino)!=identity:
            return None
        for data in result['components'].values():
            for row in data.get('rows',[]):
                if row.get('output_sha256') and not row.get('error') and row.get('status')!='ERROR':
                    output=Path(row['output_path'])
                    if (not engine._is_within(output,path) or engine._has_link_component(path,output)
                        or output.stat().st_nlink>1
                        or engine._stable_file_size_and_sha256(output)!=(row['output_size'],row['output_sha256'])):
                        return None
        # I/O must not hold the state lock or block other tabs' timer callbacks.
        with self._lock:
            if self._state['busy'] or self._state['job_id']!=state['job_id']:
                return None
        return path

    def close(self):
        with self._lock:
            self._closed = True
        self._executor.shutdown(wait=True, cancel_futures=False)
