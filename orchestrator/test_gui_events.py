import copy
from pathlib import Path

import pytest

import shrink_all
from test_shrink_all import _image_manifest_row, _write_image_manifest


def test_inspection_uses_cli_guards_without_creating_output(tmp_path):
    root = tmp_path / '日本語 入力'
    root.mkdir()
    (root / 'one.png').write_bytes(b'original')
    (root / 'ignored.mp4').write_bytes(b'video')
    output = tmp_path / 'out'
    args = shrink_all.build_parser().parse_args(['-i', str(root), '-o', str(output)])
    plan = shrink_all.plan_run(args)
    assert plan['image_files'] == [root / 'one.png']
    assert plan['video_files'] == []
    assert not output.exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ['日本語 入力']
    args.output = str(root / 'nested')
    with pytest.raises(ValueError):
        shrink_all.plan_run(args)


@pytest.mark.parametrize('problem', [None, 'missing', 'changed_source', 'error_copy'])
def test_observer_receives_only_verified_current_results(tmp_path, monkeypatch, problem):
    root = tmp_path / 'in'; root.mkdir()
    source = root / 'one.png'; source.write_bytes(b'original')
    out = tmp_path / 'out'
    def child(name, project, args):
        assert name == 'media-shrink'
        target = out / 'one.png.jpg'
        target.write_bytes(source.read_bytes())
        error = 'conversion failed' if problem == 'error_copy' else ''
        row = _image_manifest_row(source, target,
            action='COPIED_ENCODE_FAILED' if error else 'COPIED_ORIGINAL', error=error)
        _write_image_manifest(Path(f'{out}.image-manifest.csv'), [row])
        Path(f'{out}.image-errors.csv').write_text(
            'source,planned_output,error\n' + (f'{source},{target},{error}\n' if error else ''), encoding='utf-8')
        if problem == 'missing':
            Path(f'{out}.image-manifest.csv').unlink()
        if problem == 'changed_source':
            source.write_bytes(b'changed')
        return 0, ['made up stdout success 999'], 0.01
    monkeypatch.setattr(shrink_all, 'run_command', child)
    events = []
    code = shrink_all.main(['-i', str(root), '-o', str(out)], on_event=events.append)
    result = events[-1]
    assert result['kind'] == 'result'
    assert result['exit_code'] == code == (0 if problem is None else 1)
    assert result['output_dir'] == str(out)
    assert result['source_integrity_ok'] == (problem != 'changed_source')
    image = result['components']['image']
    if problem in {'missing', 'changed_source'}:
        assert image['count'] is None and 'rows' not in image
    elif problem == 'error_copy':
        assert image['errors'] == 1
        assert image['rows'][0]['action'] == 'COPIED_ENCODE_FAILED'
    else:
        assert image['count'] == 1 and image['errors'] == 0
        assert image['rows'][0]['source_path'] == str(source)
    assert 'image' in [e.get('stage') for e in events]
    assert 'verification' in [e.get('stage') for e in events]


def test_observer_failure_cannot_change_cli_exit(tmp_path, monkeypatch):
    root = tmp_path / 'in'; root.mkdir()
    out = tmp_path / 'out'
    def child(*unused):
        _write_image_manifest(Path(f'{out}.image-manifest.csv'))
        Path(f'{out}.image-errors.csv').write_text('source,planned_output,error\n', encoding='utf-8')
        return 0, [], 0.0
    monkeypatch.setattr(shrink_all, 'run_command', child)
    def observer(event):
        event.clear()
        raise RuntimeError('private error')
    assert shrink_all.main(['-i', str(root), '-o', str(out)], on_event=observer) == 0


def test_prepared_child_does_not_sync_or_fetch_python_dependencies(monkeypatch, tmp_path):
    commands = []
    def unavailable(cmd, **kwargs):
        commands.append(copy.deepcopy(cmd))
        raise FileNotFoundError('test executable unavailable')
    monkeypatch.setattr(shrink_all.subprocess, 'Popen', unavailable)
    code, _, _ = shrink_all.run_command('test', tmp_path, ['python', '-V'], prepared=True)
    assert code == 1
    assert '--no-sync' in commands[0] and '--offline' in commands[0]
