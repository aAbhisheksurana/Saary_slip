@echo off
title Salary Slip Generator - Create Desktop Icon
echo ============================================================
echo  Creating Desktop Shortcut Icon for Salary Slip Generator...
echo ============================================================
echo.

set "EXE_PATH=%~dp0dist\SalarySlipGenerator\SalarySlipGenerator.exe"
set "SHORTCUT_PATH=%USERPROFILE%\Desktop\Salary Slip Generator.lnk"
set "WORK_DIR=%~dp0dist\SalarySlipGenerator"

if not exist "%EXE_PATH%" (
    echo [INFO] Standalone EXE not found. Building it now...
    python build_exe.py
)

powershell -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut('%SHORTCUT_PATH%'); $s.TargetPath='%EXE_PATH%'; $s.WorkingDirectory='%WORK_DIR%'; $s.Save()"

echo.
echo ============================================================
echo SUCCESS! Desktop shortcut 'Salary Slip Generator' created!
echo You can now start the application anytime directly from your Desktop with 1 click.
echo ============================================================
echo.
pause
