@echo off
title Salary Slip Generator
cd /d "%~dp0"

if exist "%~dp0venv\Scripts\pythonw.exe" (
    start "" "%~dp0venv\Scripts\pythonw.exe" "%~dp0src\main.py"
) else if exist "%~dp0venv\Scripts\python.exe" (
    start "" "%~dp0venv\Scripts\python.exe" "%~dp0src\main.py"
) else (
    start "" pythonw "%~dp0src\main.py" 2>nul || python "%~dp0src\main.py"
)
