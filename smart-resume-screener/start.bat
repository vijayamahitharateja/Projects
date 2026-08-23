@echo off
echo =====================================================================
echo  Smart Resume Screener - Quick Start Launcher
echo =====================================================================
cd /d "%~dp0"

echo [1/2] Installing dependencies...
python -m pip install -r requirements.txt
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] pip install encountered an issue. Please make sure Python is in your PATH.
    pause
    exit /b %ERRORLEVEL%
)

echo [2/2] Launching Smart Resume Screener application...
python run_app.py
pause
