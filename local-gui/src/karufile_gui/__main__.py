"""Prepared loopback-only launch. No runtime dependency installation."""
import errno
import socket
import sys

from .controller import Controller, local_request_allowed

HOST = '127.0.0.1'
PORT = 8090


def check_port():
    try:
        with socket.socket() as probe:
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind((HOST, PORT))
    except OSError as exc:
        return exc
    return None


def explain_startup_failure(error=None):
    code = getattr(error, 'winerror', None) or getattr(error, 'errno', None)
    print(f'GUIを起動できません。アドレス：http://{HOST}:{PORT}')
    if code in {errno.EADDRINUSE, 10048}:
        print(f'{PORT}番が使用中です。')
        print('起動済みのKaruFileなら、上のアドレスをブラウザーで開いてください。')
        print('別のアプリが使用している場合や判断できない場合は、SEへ確認を依頼してください。')
    elif code in {errno.EACCES, errno.EPERM, 10013}:
        print('ポートを利用できません。Windowsの予約またはアクセス制限の可能性があります。')
        print('SEへポートの使用状況・予約設定の確認を依頼してください。')
    else:
        print('起動環境を確認できませんでした。起動ウィンドウの説明をSEへ伝えてください。')
    if code is not None:
        print(f'確認用エラーコード：{code}')


def main():
    error = check_port()
    if error is not None:
        explain_startup_failure(error)
        return 1
    try:
        from nicegui import app,ui,core
        from starlette.responses import PlainTextResponse
        from .page import build_page
    except ImportError:
        print('GUI環境が準備されていません。SEにlocal-guiの環境準備を依頼してください。')
        return 1
    controller=Controller()
    core.sio.eio.cors_allowed_origins=[f'http://{HOST}:{PORT}',f'http://localhost:{PORT}']
    @app.middleware('http')
    async def local_only(request,call_next):
        if not local_request_allowed(request.headers.get('host'),request.headers.get('origin'),PORT):
            return PlainTextResponse('Local browser only',status_code=403)
        return await call_next(request)
    @ui.page('/')
    def index():
        build_page(controller)
    app.on_shutdown(controller.close)
    print('KaruFileを起動します。処理中はこのウィンドウを開いたままにしてください。')
    try:
        ui.run(host=HOST,port=PORT,show=True,reload=False,on_air=False,
            title='KaruFile | ファイルの軽量化',language='ja',favicon='📁')
    except OSError as exc:
        explain_startup_failure(exc)
        return 1
    except SystemExit as exc:
        if exc.code in (None, 0):
            return 0
        # The server may lose the port between our check and its actual bind.
        explain_startup_failure(check_port())
        return 1
    finally:
        controller.close()
    return 0


if __name__=='__main__':
    sys.exit(main())
