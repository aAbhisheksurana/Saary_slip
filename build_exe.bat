@echo off
title Salary Slip Generator - Windows EXE Builder
echo ============================================================
echo  Salary Slip Generator - Windows Standalone EXE Builder
echo ============================================================
echo.
echo Step 1: Installing required libraries (PyQt6, ReportLab, openpyxl, etc.)...
pip install -r requirements.txt pyinstaller

echo.
echo Step 2: Building Standalone SalarySlipGenerator.exe...
python build_exe.py

echo.
echo Step 3: Creating Desktop Shortcut Icon...
call Create_Desktop_Shortcut.bat

echo.
echo ============================================================
echo SUCCESS! Standalone Windows EXE & Desktop Icon Created!
echo.
echo Desktop Shortcut 'Salary Slip Generator' has been added to your Desktop!
echo You can now launch the app anytime with 1 click from your Desktop.
echo ============================================================
pause
