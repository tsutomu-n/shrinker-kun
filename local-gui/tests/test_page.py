import asyncio
from pathlib import Path
import socket
import subprocess
import os

import pytest

from karufile_gui.controller import Controller
from karufile_gui import page


def controls(monkeypatch, controller):
    from nicegui import ui
    callbacks = []
    handlers = {}
    monkeypatch.setattr(ui, 'timer', lambda interval, callback, **kwargs: callbacks.append(callback))
    original = ui.button.on_click
    def capture(self, callback):
        handlers[self.text] = callback
        return original(self, callback)
    monkeypatch.setattr(ui.button, 'on_click', capture)
    before = set(ui.context.client.elements)
    page.build_page(controller)
    elements = [e for key,e in ui.context.client.elements.items() if key not in before]
    return ui, elements, handlers, callbacks[-1]


def test_input_confirmation_no_write_and_dirty_settings_block_start(tmp_path, monkeypatch):
    root=tmp_path/'日本語 資料'; root.mkdir()
    (root/'one.png').write_bytes(b'original')
    controller=Controller()
    try:
        ui, elements, handlers, poll = controls(monkeypatch,controller)
        from nicegui import run
        async def immediate(fn,*args):
            return fn(*args)
        monkeypatch.setattr(run,'io_bound',immediate)
        monkeypatch.setattr(page,'environment_issues',lambda *a: [])
        next(e for e in elements if isinstance(e,ui.input) and e.label=='入力フォルダーまたはPDF').value=str(root)
        asyncio.run(handlers['内容を確認する']())
        assert not (tmp_path/'日本語 資料_軽量化').exists()
        assert any(isinstance(e,ui.label) and '画像 1件' in e.text for e in elements)
        output=next(e for e in elements if isinstance(e,ui.input) and e.label=='完成ファイルの保存先')
        assert output.value == str(tmp_path/'日本語 資料_軽量化')
        output.value=str(tmp_path/'other')
        poll()
        start=next(e for e in elements if isinstance(e,ui.button) and e.text=='軽量化を始める')
        assert start.enabled is False
        assert controller.snapshot()['request'] is None
    finally:
        controller.close()


def test_excel_selection_is_exact_and_not_carried_to_a_different_input(tmp_path, monkeypatch):
    first=tmp_path/'first'; second=tmp_path/'second'
    first.mkdir();second.mkdir()
    for root in (first,second):
        (root/'写真[1].xlsx').write_bytes(b'original ZIP')
        (root/'写真1.xlsx').write_bytes(b'neighbor ZIP')
    controller=Controller()
    try:
        ui,elements,handlers,poll=controls(monkeypatch,controller)
        from nicegui import run
        async def immediate(fn,*args):return fn(*args)
        monkeypatch.setattr(run,'io_bound',immediate)
        monkeypatch.setattr(page,'environment_issues',lambda *a:[])
        input_box=next(e for e in elements if isinstance(e,ui.input) and e.label=='入力フォルダーまたはPDF')
        input_box.value=str(first)
        asyncio.run(handlers['内容を確認する']())
        table=next(e for e in elements if isinstance(e,ui.table) and e.selection=='multiple')
        table.selected=[{'path':'写真[1].xlsx'}]
        asyncio.run(handlers['内容を確認する']())
        assert any(isinstance(e,ui.label) and 'Excel 1件' in e.text for e in elements)
        # Clicking before the next UI timer tick must not carry permission to a new root.
        input_box.value=str(second)
        asyncio.run(handlers['内容を確認する']())
        assert table.selected==[]
        assert any(isinstance(e,ui.label) and 'Excel 0件' in e.text for e in elements)
    finally:
        controller.close()


@pytest.mark.skipif(os.name!='nt',reason='Windows launcher')
def test_launcher_reports_port_conflict_in_japanese():
    root=Path(__file__).resolve().parents[2]
    with socket.socket() as guard:
        try:
            guard.bind(('127.0.0.1',8090)); guard.listen()
        except OSError:
            pass
        result=subprocess.run(['cmd.exe','/d','/c',str(root/'run-karufile.cmd')],
            input='\n',capture_output=True,encoding='utf-8',errors='replace',timeout=20,
            env={**os.environ,'PYTHONUTF8':'1'})
    assert result.returncode == 1, result.stdout+result.stderr
    assert '8090' in result.stdout and '使用中' in result.stdout
