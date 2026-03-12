@echo off
cd /d "%~dp0"
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Python script failed. Make sure Python is installed.
    pause
) else (
    echo.
    echo Done! You can close this window.
    pause
)
