@echo off
title Salary Slip Generator - Create Desktop Icon
echo ============================================================
echo  Creating Desktop Shortcut Icon for Salary Slip Generator...
echo ============================================================
echo.

cd /d "%~dp0"

set "VENV_PYTHON=%~dp0venv\Scripts\python.exe"

if exist "%VENV_PYTHON%" (
    if exist "%~dp0create_shortcut.py" (
        "%VENV_PYTHON%" "%~dp0create_shortcut.py"
        goto :done
    )
)

set "PYTHONW_PATH=%~dp0venv\Scripts\pythonw.exe"
set "MAIN_PY=%~dp0src\main.py"
set "ICON_PATH=%~dp0app_icon.ico"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -COM WScript.Shell).CreateShortcut(\"$d\Salary Slip Generator.lnk\"); $s.TargetPath='%PYTHONW_PATH%'; $s.Arguments='\"%MAIN_PY%\"'; $s.WorkingDirectory='%~dp0'; if(Test-Path '%ICON_PATH%'){$s.IconLocation='%ICON_PATH%'}; $s.Save()"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=Join-Path $env:USERPROFILE 'OneDrive\Desktop'; if(Test-Path $d){ $s=(New-Object -COM WScript.Shell).CreateShortcut(\"$d\Salary Slip Generator.lnk\"); $s.TargetPath='%PYTHONW_PATH%'; $s.Arguments='\"%MAIN_PY%\"'; $s.WorkingDirectory='%~dp0'; if(Test-Path '%ICON_PATH%'){$s.IconLocation='%ICON_PATH%'}; $s.Save() }"

:done
echo.
echo ============================================================
echo SUCCESS! Desktop shortcut 'Salary Slip Generator' created!
echo You can now start the application anytime directly from your Desktop.
echo ============================================================
echo.
pause
