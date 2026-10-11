import errno
import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

from karufile_gui import __main__ as launch


def test_busy_port_reports_address_and_next_steps_without_starting(monkeypatch, capsys):
    with socket.socket() as occupied:
        occupied.bind(('127.0.0.1', 0))
        occupied.listen()
        port = occupied.getsockname()[1]
        monkeypatch.setattr(launch, 'PORT', port, raising=False)
        assert launch.main() == 1
        text = capsys.readouterr().out
        assert f'http://127.0.0.1:{port}' in text
        assert '使用中' in text and 'ブラウザー' in text and 'SE' in text
        # The original listener remains available after the failed launch.
        with socket.create_connection(('127.0.0.1', port), timeout=2):
            pass


@pytest.mark.parametrize('code,expected,unexpected', [
    (errno.EACCES, 'アクセス制限', '使用中です'),
    (errno.EIO, '起動できません', '使用中です'),
])
def test_other_bind_errors_are_not_mislabeled_as_port_conflicts(monkeypatch, capsys, code, expected, unexpected):
    class DeniedSocket:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def setsockopt(self, *args): pass
        def bind(self, *args): raise OSError(code, 'private diagnostic text')
    monkeypatch.setattr(launch.socket, 'socket', DeniedSocket)
    assert launch.main() == 1
    text = capsys.readouterr().out
    assert expected in text and unexpected not in text
    assert 'private diagnostic text' not in text


@pytest.mark.parametrize('failure', [SystemExit(3), OSError(errno.EADDRINUSE, 'private server error')])
def test_framework_failure_after_preflight_has_a_japanese_message_and_closes_controller(monkeypatch, capsys, failure):
    from nicegui import ui
    with socket.socket() as candidate:
        candidate.bind(('127.0.0.1', 0))
        port = candidate.getsockname()[1]
    monkeypatch.setattr(launch, 'PORT', port, raising=False)
    closed = []
    class IdleController:
        def close(self): closed.append(True)
    monkeypatch.setattr(launch, 'Controller', IdleController)
    def fail(**kwargs): raise failure
    monkeypatch.setattr(ui, 'run', fail)
    assert launch.main() == 1
    assert '起動できません' in capsys.readouterr().out
    assert closed


def test_successful_start_keeps_loopback_and_closes_controller(monkeypatch):
    from nicegui import core, ui
    with socket.socket() as candidate:
        candidate.bind(('127.0.0.1', 0))
        port = candidate.getsockname()[1]
    monkeypatch.setattr(launch, 'PORT', port)
    closed = []
    class IdleController:
        def close(self): closed.append(True)
    monkeypatch.setattr(launch, 'Controller', IdleController)
    calls = []
    monkeypatch.setattr(ui, 'run', lambda **kwargs: calls.append(kwargs))
    assert launch.main() == 0
    assert calls[0]['host'] == '127.0.0.1' and calls[0]['port'] == port
    assert calls[0]['reload'] is False and calls[0]['on_air'] is False
    assert core.sio.eio.cors_allowed_origins == [f'http://127.0.0.1:{port}', f'http://localhost:{port}']
    assert closed


def test_real_framework_bind_race_is_handled_without_a_traceback(tmp_path):
    # Take the port inside Server.run: the initial check succeeds, actual bind fails.
    script = tmp_path / 'startup-race.py'
    script.write_text('''import socket
from nicegui import helpers
from nicegui.server import Server
from karufile_gui import __main__ as launch
helpers.schedule_browser = lambda *args: None
with socket.socket() as candidate:
    candidate.bind(('127.0.0.1', 0))
    launch.PORT = candidate.getsockname()[1]
original = Server.run
occupied = socket.socket()
def race(self, *args, **kwargs):
    if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
        occupied.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    occupied.bind(('127.0.0.1', launch.PORT))
    occupied.listen()
    return original(self, *args, **kwargs)
Server.run = race
try:
    raise SystemExit(launch.main())
finally:
    occupied.close()
''', encoding='utf-8')
    result = subprocess.run([sys.executable, str(script)], cwd=Path(__file__).resolve().parents[2],
        capture_output=True, encoding='utf-8', errors='replace', timeout=25,
        env={**{k:v for k,v in os.environ.items() if k!='PYTEST_CURRENT_TEST'}, 'PYTHONUTF8':'1'})
    assert result.returncode == 1
    assert '使用中' in result.stdout and 'http://127.0.0.1:' in result.stdout
    assert 'Traceback' not in result.stdout + result.stderr
