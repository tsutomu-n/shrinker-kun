# KaruFile 通常軽量化GUI

利用手順と準備は[利用者マニュアル](../MANUAL.md#画面で通常の軽量化を使う)、
結果・通知・prepared起動の契約は[技術リファレンス](../docs/REFERENCE.md#通常軽量化のローカルgui)を参照してください。

`src/karufile_gui/page.py`は画面、`controller.py`は要求・1ジョブの状態・結果表示、
`__main__.py`はloopback/Host/Originと起動・終了を担当します。
実際の変換は既存orchestratorと各processorが行います。
通常CLIとWeb掲載用GUIには依存を追加しません。このprojectはKaruFile checkout内で利用します。

```powershell
uv sync --project local-gui --extra dev
.\run-karufile.cmd
uv run --project local-gui --extra dev python -m pytest -q local-gui/tests
uv run --project local-gui python -m compileall -q local-gui/src local-gui/tests
```

コマンドはrootから実行します。preparedの各processor、動画の外部ツールの準備も必要です。
初版の自動/画面検証と実データ受入の区別は[検証記録](../docs/validation/2026-10-11-local-gui/README.md)に記録します。
