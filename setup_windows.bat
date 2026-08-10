@echo off
title Salary Slip Generator - Windows Setup
cd /d "%~dp0"

echo ============================================================
echo  Salary Slip Generator - Automatic System Setup
echo  Developed by Askin Softech
echo ============================================================
echo.

set "PY_CMD="

python --version >nul 2>&1
if %errorlevel% equ 0 set "PY_CMD=python"
if not "%PY_CMD%"=="" goto :python_found

py --version >nul 2>&1
if %errorlevel% equ 0 set "PY_CMD=py"
if not "%PY_CMD%"=="" goto :python_found

python3 --version >nul 2>&1
if %errorlevel% equ 0 set "PY_CMD=python3"
if not "%PY_CMD%"=="" goto :python_found

if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PY_CMD=%LocalAppData%\Programs\Python\Python312\python.exe"
if not "%PY_CMD%"=="" goto :python_found

if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PY_CMD=%LocalAppData%\Programs\Python\Python311\python.exe"
if not "%PY_CMD%"=="" goto :python_found

if exist "%LocalAppData%\Programs\Python\Python310\python.exe" set "PY_CMD=%LocalAppData%\Programs\Python\Python310\python.exe"
if not "%PY_CMD%"=="" goto :python_found

if exist "C:\Python312\python.exe" set "PY_CMD=C:\Python312\python.exe"
if not "%PY_CMD%"=="" goto :python_found

if exist "C:\Python311\python.exe" set "PY_CMD=C:\Python311\python.exe"
if not "%PY_CMD%"=="" goto :python_found

if exist "C:\Python310\python.exe" set "PY_CMD=C:\Python310\python.exe"
if not "%PY_CMD%"=="" goto :python_found

:no_python
echo.
echo ============================================================
echo [ERROR] Python is NOT installed on this PC!
echo.
echo Solution:
echo 1. Download Python 3.10+ from https://www.python.org/downloads/
echo 2. During installation, CHECK the box:
echo    "[X] Add Python to PATH"
echo 3. After installing Python, double-click 'Setup.bat' again.
echo ============================================================
echo.
pause
exit /b 1

:python_found
echo [1/3] Python detected: %PY_CMD%
echo.

if exist "%~dp0venv\Scripts\python.exe" goto :venv_ready

echo [2/3] Creating virtual environment (venv)...
"%PY_CMD%" -m venv "%~dp0venv"
if %errorlevel% neq 0 goto :venv_failed
goto :venv_ready

:venv_failed
echo.
echo [ERROR] Failed to create virtual environment.
echo Please ensure write permissions in this folder.
echo.
pause
exit /b 1

:venv_ready
echo [2/3] Virtual environment ready.
echo.

set "VENV_PYTHON=%~dp0venv\Scripts\python.exe"
set "VENV_PYTHONW=%~dp0venv\Scripts\pythonw.exe"
set "MAIN_PY=%~dp0src\main.py"
set "ICON_PATH=%~dp0app_icon.ico"

echo [3/3] Installing required packages...
echo Please wait, this may take 1-2 minutes depending on your internet speed...
"%VENV_PYTHON%" -m pip install --upgrade pip >nul 2>&1
"%VENV_PYTHON%" -m pip install --prefer-binary -r "%~dp0requirements.txt"

if exist "%~dp0migrate_db.py" (
    echo Initializing Database...
    "%VENV_PYTHON%" "%~dp0migrate_db.py" >nul 2>&1
)

echo.
echo Creating Desktop Shortcut...
if exist "%~dp0create_shortcut.py" (
    "%VENV_PYTHON%" "%~dp0create_shortcut.py"
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -COM WScript.Shell).CreateShortcut(\"$d\Salary Slip Generator.lnk\"); $s.TargetPath='%VENV_PYTHONW%'; $s.Arguments='\"%MAIN_PY%\"'; $s.WorkingDirectory='%~dp0'; if(Test-Path '%ICON_PATH%'){$s.IconLocation='%ICON_PATH%'}; $s.Save()"
)

echo.
echo ============================================================
echo   SUCCESS! Setup completed successfully!
echo   Desktop Shortcut 'Salary Slip Generator' created!
echo ============================================================
echo.
echo Launching Salary Slip Generator...
echo.

if exist "%VENV_PYTHONW%" (
    start "" "%VENV_PYTHONW%" "%MAIN_PY%"
) else (
    start "" "%VENV_PYTHON%" "%MAIN_PY%"
)

echo.
echo Setup finished. Press any key to exit this window.
pause
