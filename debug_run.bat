@echo off
title Salary Slip Generator - Debug Runner
cd /d "%~dp0"

echo ============================================================
echo      Salary Slip Generator - Debug Diagnostics Mode
echo ============================================================
echo.

if exist "%~dp0venv\Scripts\python.exe" (
    echo [INFO] Running using virtual environment Python...
    "%~dp0venv\Scripts\python.exe" "%~dp0src\main.py"
) else (
    echo [INFO] Virtual environment not found. Running using system Python...
    python "%~dp0src\main.py"
)

echo.
echo ============================================================
echo Process finished with exit code: %errorlevel%
echo ============================================================
echo.
pause
