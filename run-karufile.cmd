@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist "%~dp0local-gui\.venv\Scripts\python.exe" (
  echo GUI環境が未セットアップです。SEへ準備を依頼してください。
  echo 準備手順: uv sync --project local-gui --extra dev
  pause
  exit /b 1
)
"%~dp0local-gui\.venv\Scripts\python.exe" -m karufile_gui
if errorlevel 1 (
  echo 起動または実行に失敗しました。上の説明を確認してください。
  pause
  exit /b 1
)
endlocal
