@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Khong tim thay moi truong .venv! Hay tao venv theo README.md truoc.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" run_https.py
pause
