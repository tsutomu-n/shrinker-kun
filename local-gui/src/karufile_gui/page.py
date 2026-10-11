"""通常軽量化の日本語画面。完成物を静的公開しない。"""
from __future__ import annotations

import os
from pathlib import Path

from .controller import Request, STAGES, clean_path, inspect_request, environment_issues, present_result

CSS = '''
:root { --ink:#17352d; --muted:#587068; --paper:#fbfcf9; --line:#dce5dc; }
body { background:#eef2eb; color:var(--ink); font-family:"Yu Gothic UI","Meiryo",sans-serif; }
.shell { width:100%; max-width:1160px; margin:auto; padding:32px 36px 56px; gap:24px; }
.brand { font-size:14px; font-weight:750; letter-spacing:.13em; }
.headline { font-size:clamp(26px,3.1vw,40px); font-weight:750; line-height:1.45; letter-spacing:-.035em; }
.quiet { color:var(--muted); font-size:14px; line-height:1.7; }
.workbench { display:grid; grid-template-columns:minmax(0,1.3fr) minmax(0,1fr); gap:24px; width:100%; align-items:start; }
.paper { background:var(--paper); border:1px solid var(--line); box-shadow:0 3px 12px #163b2610; border-radius:18px; padding:24px; width:100%; gap:16px; }
.section-title { font-size:19px; font-weight:700; }
.step-number { font-size:12px; font-weight:750; letter-spacing:.1em; color:#537746; }
.result-paper { position:sticky; top:24px; }
.notice { background:#edf3e6; border-left:3px solid #688a49; border-radius:5px; padding:12px 14px; font-size:13px; line-height:1.7; width:100%; }
.target { font-size:16px; font-weight:650; line-height:1.8; }
.path { overflow-wrap:anywhere; word-break:break-word; font-size:13px; color:var(--muted); }
.q-table td { white-space:normal; overflow-wrap:anywhere; }
.q-field { min-width:0; }
.q-btn { text-transform:none; }
.q-radio__label { line-height:1.6; }
.error-text { color:#a13c32; white-space:pre-line; line-height:1.8; }
.counts { display:flex; flex-wrap:wrap; gap:8px; width:100%; }
.metric { border:1px solid var(--line); padding:7px 12px; border-radius:8px; font-size:13px; }
@media(max-width:800px) { .shell { padding:20px 16px 40px; } .workbench { grid-template-columns:1fr; } .result-paper { position:static; } .paper { padding:20px; } }
@media(prefers-reduced-motion:reduce) { *,*::before,*::after { animation:none!important; transition:none!important; } }
'''


def choose_path(kind, initial=''):
    import tkinter as tk
    from tkinter import filedialog
    window=tk.Tk(); window.withdraw(); window.attributes('-topmost',True)
    try:
        options=dict(parent=window,initialdir=initial if initial and Path(initial).is_dir() else None)
        if kind=='pdf':
            return filedialog.askopenfilename(title='PDFを1冊選択',filetypes=[('PDF','*.pdf')],**options)
        return filedialog.askdirectory(title='入力フォルダーを選択' if kind=='input' else '保存先を選択',**options)
    finally:
        window.destroy()


def build_page(controller):
    from nicegui import ui, run
    ui.colors(primary='#315e43',secondary='#697e45',negative='#a13c32')
    ui.add_css(CSS)
    ready=None
    scan_busy=False
    shown_job=None
    shown_result=None
    excel_root=None
    initial=controller.snapshot()
    restored=initial['request'] or Request('')

    with ui.column().classes('shell'):
        with ui.row().classes('w-full justify-between items-center'):
            ui.label('KaruFile').classes('brand')
            ui.label('このPCで処理・原本は残ります').classes('quiet')
        with ui.column().classes('gap-2'):
            ui.label('ファイルを軽く、原本はそのまま。').classes('headline')
            ui.label('用途と入力を選んで、内容を確認してから始めましょう。').classes('quiet')
        with ui.element('div').classes('workbench'):
            with ui.column().classes('w-full gap-5'):
                with ui.card().classes('paper'):
                    ui.label('01 / 用途').classes('step-number')
                    ui.label('何を軽くしますか？').classes('section-title')
                    preset=ui.radio({'standard':'PDF・画像の軽量化',
                                     'compact':'動画を含む軽量化（画像も強めに圧縮）'},value=restored.preset)
                    ui.label('Excelは詳細設定で選んだファイルだけを処理します。').classes('quiet')
                with ui.card().classes('paper'):
                    ui.label('02 / 入力と保存先').classes('step-number')
                    input_box=ui.input('入力フォルダーまたはPDF',value=restored.input,
                        placeholder='フォルダー・PDFを選択、またはパスを貼り付け').props('outlined').classes('w-full')
                    async def pick(kind):
                        nonlocal scan_busy,ready
                        if scan_busy or controller.snapshot()['busy']:
                            return
                        scan_busy=True; poll()
                        try:
                            chosen=await run.io_bound(choose_path,kind,input_box.value if kind!='output' else output_box.value)
                            if chosen:
                                (output_box if kind=='output' else input_box).value=chosen
                                ready=None
                        except Exception:
                            ui.notify('選択画面を開けません。入力欄にパスを貼り付けてください',type='warning')
                        finally:
                            scan_busy=False; poll()
                    with ui.row().classes('gap-2 flex-wrap'):
                        folder_button=ui.button('フォルダーを選ぶ',icon='folder_open',on_click=lambda:pick('input')).props('outline')
                        pdf_button=ui.button('PDFを1冊選ぶ',icon='description',on_click=lambda:pick('pdf')).props('outline')
                    output_box=ui.input('完成ファイルの保存先',value=restored.output,
                        placeholder='空欄なら、入力の隣に「_軽量化」を作成').props('outlined').classes('w-full')
                    output_button=ui.button('保存先を選ぶ',icon='folder_open',on_click=lambda:pick('output')).props('flat')
                    ui.label('入力と同じ場所・入力の内側には保存できません。').classes('quiet')
                    with ui.expansion('詳細設定',icon='tune').classes('w-full'):
                        image_format=ui.select({'jpeg':'JPEG（既定）','png':'PNG','webp':'WebP'},
                            value=restored.image_format,label='単独画像の出力形式').props('outlined').classes('w-full')
                        strip_exif=ui.checkbox('画像のEXIF情報を除去する',value=restored.strip_exif)
                        pdf_preview=ui.checkbox('PDFの原本と完成物の比較資料を作る',value=restored.pdf_preview)
                        ui.label('Excelの対象を選択（初期状態は選択なし）').classes('quiet')
                        excel_table=ui.table(columns=[dict(name='path',label='Excelファイル',field='path',align='left')],
                            rows=[],row_key='path',selection='multiple',pagination=5).classes('w-full')
                        ui.label('「内容を確認する」で一覧を読み込みます。チェックしたExcelの画像だけを軽量化します。').classes('quiet')
                        remove_audio=ui.checkbox('動画の音声を除去して軽量化する',value=restored.remove_audio)
                        video_safe=ui.checkbox('動画の形式を厳格に判定する（safe）',value=restored.video_safe)
                        ui.label('動画の設定は「動画を含む軽量化」で使えます。字体置換などのPDF追加処理は従来のCLIから実行できます。').classes('quiet')
                with ui.card().classes('paper'):
                    ui.label('03 / 内容を確認して実行').classes('step-number')
                    target_text=ui.label('入力を選んだら、内容を確認してください').classes('target')
                    planned_output=ui.label('').classes('path')
                    impacts=ui.label('画像だけのスキャンPDFはグレーになります。通常のPDF圧縮で字体は変わりません。').classes('notice')
                    issues_text=ui.label('').classes('error-text')
                    async def inspect():
                        nonlocal ready,scan_busy,excel_root
                        if scan_busy or controller.snapshot()['busy']:
                            return
                        ready=None; scan_busy=True; issues_text.text=''; poll()
                        try:
                            # Handle root changes immediately; a click can precede the next timer tick.
                            if excel_root!=clean_path(input_box.value or ''):
                                excel_table.rows=[]; excel_table.selected=[]; excel_table.update()
                            req=request()
                            planned_request=req
                            plan=await run.io_bound(inspect_request,req)
                            if plan is None:
                                return
                            # A user can edit between tabs while I/O is in progress; never approve stale settings.
                            if req != request():
                                issues_text.text='設定が変わりました。内容を確認し直してください'; return
                            selected={r['path'] for r in excel_table.selected}
                            excel_table.rows=plan['excel']
                            excel_table.selected=[r for r in plan['excel'] if r['path'] in selected]
                            excel_root=clean_path(input_box.value or '')
                            excel_table.update()
                            if not output_box.value.strip():
                                output_box.value=plan['output_dir']
                            req=request()
                            if req.excel != planned_request.excel:
                                plan=await run.io_bound(inspect_request,req)
                            issues=await run.io_bound(environment_issues,plan,req)
                            if req != request():
                                issues_text.text='設定が変わりました。内容を確認し直してください'; return
                            target_text.text=' / '.join(f'{name} {plan["counts"][key]}件' for key,name in
                                [('pdf','PDF'),('image','画像'),('excel','Excel'),('video','動画')])
                            planned_output.text='保存先：'+plan['output_dir']
                            impacts.text=('画像だけのスキャンPDFはグレーになります。原本は変更しません。'
                                + (' 動画を含み、画像の圧縮も強くなります。' if req.preset=='compact' else ' 動画は対象に含みません。')
                                + (' 選んだ動画から音声を除去します。' if req.remove_audio else '')
                                + (' 画像のEXIF情報を除去します。' if req.strip_exif else '')
                                + (' PDF処理でqpdfが未準備の場合は既存機能で自動取得します。' if plan['counts']['pdf'] else ''))
                            issues_text.text='\n'.join(issues)
                            if not issues and any(plan['counts'].values()):
                                ready=req
                            elif not issues:
                                issues_text.text='対象ファイルがありません。Excelは詳細設定で選択し、もう一度確認してください。'
                        except (OSError,RuntimeError,ValueError) as exc:
                            # Path-guard errors are useful to the local operator; no exception body is logged.
                            issues_text.text='入力・保存先を確認してください：'+str(exc)
                        except Exception:
                            issues_text.text='一覧を読み込めません。フォルダーの接続と設定を確認してください'
                        finally:
                            scan_busy=False; poll()
                    inspect_button=ui.button('内容を確認する',icon='checklist',on_click=inspect).props('outline').classes('w-full')
                    def start(dry=False):
                        if ready is None or ready != request():
                            ui.notify('入力・設定の内容を確認し直してください',type='warning'); return
                        if controller.start(ready,dry_run=dry):
                            poll()
                    start_button=ui.button('軽量化を始める',icon='play_arrow',on_click=lambda:start(False)).classes('w-full py-2')
                    dry_button=ui.button('完成物を作らず検査する',on_click=lambda:start(True)).props('flat').classes('w-full')
                    ui.label('検査でも状態・レポートが更新される場合があります。').classes('quiet')
            with ui.column().classes('w-full gap-5'):
                with ui.card().classes('paper result-paper'):
                    ui.label('今回の処理').classes('step-number')
                    headline=ui.label('結果がここに表示されます').classes('section-title')
                    progress_row=ui.row().classes('items-center gap-3')
                    with progress_row:
                        spinner=ui.spinner(size='sm')
                        progress_text=ui.label(STAGES['idle']).classes('quiet')
                    job_text=ui.label('').classes('path')
                    count_box=ui.row().classes('counts')
                    size_text=ui.label('').classes('target')
                    result_path=ui.label('').classes('path')
                    help_text=ui.label('').classes('quiet')
                    result_table=ui.table(columns=[
                        dict(name='path',label='元ファイル',field='path',align='left'),
                        dict(name='status',label='結果',field='status',align='left'),
                        dict(name='message',label='理由・確認事項',field='message',align='left')],
                        rows=[],row_key='key',pagination=8).classes('w-full')
                    async def open_output():
                        try:
                            folder=await run.io_bound(controller.output_to_open)
                            if folder and os.name=='nt':
                                os.startfile(str(folder))
                            else:
                                ui.notify('完成物を確認できません。表示された保存先と接続を確認してください',type='warning')
                        except (OSError,RuntimeError,ValueError):
                            ui.notify('保存先または完成物が変わっています。接続と今回の結果を確認してください',type='warning')
                    open_button=ui.button('完成フォルダーを開く',icon='folder_open',on_click=open_output).props('outline').classes('w-full')
                    ui.label('処理中にタブを閉じても処理は続きます。同じアドレスで開き直すと今回の結果を確認できます。').classes('quiet')
                    ui.label('安全な途中停止は未対応です。起動ウィンドウは処理が終わるまで開いておいてください。').classes('quiet')
        ui.label('ホームページ入稿用の写真・図版は、media-shrink-tool / run-web-public.cmd から起動できます。同じ入力・保存先で両画面を同時に実行しないでください。').classes('quiet')

    def request():
        return Request(input_box.value or '',output_box.value or '',preset.value,image_format.value,
            bool(strip_exif.value),tuple(sorted(r['path'] for r in excel_table.selected))
            if clean_path(input_box.value or '')==excel_root else (),
            bool(remove_audio.value),bool(video_safe.value),bool(pdf_preview.value))

    def poll():
        nonlocal shown_job,shown_result
        state=controller.snapshot()
        busy=state['busy'] or scan_busy
        if not busy and excel_root is not None and clean_path(input_box.value or '')!=excel_root and excel_table.rows:
            excel_table.rows=[]; excel_table.selected=[]; excel_table.update()
        for element in (input_box,output_box,preset,image_format,strip_exif,pdf_preview,
                        folder_button,pdf_button,output_button,inspect_button):
            element.set_enabled(not busy)
        excel_table.props('selection=none' if busy else 'selection=multiple')
        remove_audio.set_enabled(not busy and preset.value=='compact')
        video_safe.set_enabled(not busy and preset.value=='compact')
        if preset.value!='compact':
            remove_audio.value=video_safe.value=False
        can_start=not busy and ready is not None and ready==request()
        start_button.set_enabled(can_start); dry_button.set_enabled(can_start)
        spinner.set_visibility(busy)
        progress_text.text=STAGES['inspection'] if scan_busy else STAGES.get(state['stage'],'処理中です')
        if shown_job!=state['job_id']:
            shown_job=state['job_id']; shown_result=None
            count_box.clear(); size_text.text=result_path.text=help_text.text=''
            result_table.rows=[]; result_table.update()
            headline.text='処理中です' if state['busy'] else '結果がここに表示されます'
        job_text.text=('今回の実行：'+state['job_id'][:8]) if state['job_id'] else ''
        if state['error']:
            headline.text=state['error']
        result=state['result']
        if result is not None and not state['busy'] and shown_result!=state['job_id']:
            shown_result=state['job_id']
            view=present_result(result)
            headline.text=view['headline']; size_text.text=view['size_text']
            result_path.text=result['output_dir'] if not result['dry_run'] and result.get('source_integrity_ok') else ''
            count_box.clear()
            with count_box:
                for key,label in [('success','成功'),('protected','原本保持'),('error','失敗'),('unknown','未確認の処理'),('planned','検査済み')]:
                    if view['counts'][key]:
                        ui.label(f'{label} {view["counts"][key]}件').classes('metric')
            root=Path(result['input_dir'])
            rows=view['rows']
            for row in rows:
                try:
                    row['path']=str(Path(row['path']).relative_to(root if root.is_dir() else root.parent))
                except ValueError:
                    pass
            result_table.rows=rows; result_table.update()
            help_text.text=('失敗・未確認の行を確認し、入力形式や保存先の接続を確認してください。原本保持は、変更せずコピーした結果です。'
                if result['exit_code'] else '検査では完成物を作りません。内容を確認し、「軽量化を始める」で実行できます。'
                if result['dry_run'] else '完成ファイルは、使う前に見た目や再生を確認してください。容量が増える場合もあります。')
        open_button.set_enabled(bool(not busy and result and not result['dry_run']
            and result.get('source_integrity_ok') and any(present_result(result)['counts'][k] for k in ('success','protected'))))
    poll()
    ui.timer(.25,poll)
