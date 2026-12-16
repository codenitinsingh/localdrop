@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==================================================
echo   LocalDrop - Zero-Config Wi-Fi File Transfer
echo ==================================================

where uv >nul 2>&1
if %errorlevel%==0 (
    if not exist ".venv" (
        echo [Setup] Creating lightweight .venv with uv...
        uv venv .venv
    )
    echo [Setup] Syncing dependencies...
    uv pip install -q --python .venv\Scripts\python.exe -e .
    set "PY_EXE=.venv\Scripts\python.exe"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Neither uv nor Python was found in PATH.
        pause
        exit /b 1
    )
    if not exist ".venv" (
        echo [Setup] Creating .venv...
        python -m venv .venv
    )
    .venv\Scripts\python.exe -m pip install -q -e .
    set "PY_EXE=.venv\Scripts\python.exe"
)

echo.
"%PY_EXE%" -c "from backend.core.config import AppSettings, print_qr_terminal; c=AppSettings(); print('Desktop Dashboard : http://127.0.0.1:' + str(c.port)); print('Mobile Wi-Fi URL  :', c.mobile_url); print('FTP Bridge        :', c.ftp_url); print('Shared Folder     :', c.shared_dir); print('\nScan QR with your phone camera:'); print_qr_terminal(c.mobile_url)"
echo.

start "" "http://127.0.0.1:8080"
"%PY_EXE%" -m uvicorn backend.main:app --host 0.0.0.0 --port 8080
