"""Automatic Build Script for Salary Slip Generator Windows Executable."""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def main():
    print("=" * 60)
    print(" Building Salary Slip Generator Windows Executable")
    print("=" * 60)

    project_dir = Path(__file__).parent.resolve()
    os.chdir(project_dir)

    # 1. Install dependencies
    print("\n[1/4] Checking and installing required dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=False)
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=False)

    # 2. Run PyInstaller
    print("\n[2/4] Building standalone EXE file...")
    main_script = project_dir / "src" / "main.py"
    logo_file = project_dir / "data" / "logos" / "askin_softech_logo.png"

    # Path separator for PyInstaller --add-data: ';' on Windows, ':' on Posix
    sep = ";" if os.name == "nt" else ":"
    add_logo = f"{project_dir / 'data' / 'logos'}{sep}data/logos"
    add_assets = f"{project_dir / 'src' / 'assets'}{sep}src/assets"
    add_nunito = f"{project_dir / 'nunito_fonts'}{sep}nunito_fonts"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--onedir",
        "--name", "SalarySlipGenerator",
        "--paths", str(project_dir / "src"),
        "--collect-all", "app",
        "--collect-all", "openpyxl",
        "--collect-all", "reportlab",
        "--collect-all", "PIL",
        "--add-data", add_logo,
        "--add-data", add_assets,
        "--add-data", add_nunito,
        "--hidden-import", "PyQt6.QtCore",
        "--hidden-import", "PyQt6.QtGui",
        "--hidden-import", "PyQt6.QtWidgets",
        "--hidden-import", "reportlab",
        "--hidden-import", "openpyxl",
        "--hidden-import", "sqlalchemy",
        "--hidden-import", "PIL",
        "--hidden-import", "pandas",
        str(main_script)
    ]

    result = subprocess.run(cmd)
    if result.returncode != 0:
        print("\n[ERROR] PyInstaller build failed! Please check errors above.")
        input("\nPress Enter to exit...")
        sys.exit(1)

    # 3. Locate build folder and create launcher scripts
    dist_dir = project_dir / "dist"
    target_name = "SalarySlipGenerator.exe" if os.name == "nt" else "SalarySlipGenerator"
    dist_exe = dist_dir / target_name

    if not dist_exe.exists():
        dist_exe = dist_dir / "SalarySlipGenerator" / target_name
        if dist_exe.exists():
            dist_dir = dist_dir / "SalarySlipGenerator"
        else:
            print(f"\n[ERROR] Compiled executable not found at {dist_exe}!")
            input("\nPress Enter to exit...")
            sys.exit(1)

    print(f"\n[3/5] Successfully created executable at:\n      {dist_exe}")

    # Prepare data subfolder inside dist_dir for portability
    dist_data_dir = dist_dir / "data"
    dist_logos_dir = dist_data_dir / "logos"
    dist_payslips_dir = dist_data_dir / "generated_payslips"
    dist_logos_dir.mkdir(parents=True, exist_ok=True)
    dist_payslips_dir.mkdir(parents=True, exist_ok=True)

    # Copy logos to dist data dir if present
    src_logos = project_dir / "data" / "logos"
    if src_logos.exists():
        for logo_item in src_logos.glob("*"):
            if logo_item.is_file():
                shutil.copy2(logo_item, dist_logos_dir / logo_item.name)

    # Add quick launcher bat file inside dist_dir for Windows
    launch_bat = dist_dir / "run_app.bat"
    launch_bat.write_text('@echo off\r\nstart "" "%~dp0SalarySlipGenerator.exe"\r\n', encoding="utf-8")

    # Add SalarySlipGenerator.bat for direct launching
    salary_slip_bat = dist_dir / "SalarySlipGenerator.bat"
    salary_slip_bat_content = (
        "@echo off\r\n"
        'title "Salary Slip Generator"\r\n'
        'if exist "%~dp0SalarySlipGenerator.exe" (\r\n'
        '    start "" "%~dp0SalarySlipGenerator.exe"\r\n'
        ') else if exist "%~dp0SalarySlipGenerator\\SalarySlipGenerator.exe" (\r\n'
        '    start "" "%~dp0SalarySlipGenerator\\SalarySlipGenerator.exe"\r\n'
        ') else (\r\n'
        "    echo [ERROR] SalarySlipGenerator.exe not found!\r\n"
        "    pause\r\n"
        ")\r\n"
    )
    salary_slip_bat.write_text(salary_slip_bat_content, encoding="utf-8")

    # Add Create Desktop Shortcut script inside dist_dir
    shortcut_bat = dist_dir / "Create_Desktop_Shortcut.bat"
    shortcut_bat_content = (
        "@echo off\r\n"
        'title "Salary Slip Generator - Create Desktop Icon"\r\n'
        "echo ============================================================\r\n"
        "echo  Creating Desktop Shortcut Icon for Salary Slip Generator...\r\n"
        "echo ============================================================\r\n"
        "echo.\r\n"
        'set "EXE_PATH=%~dp0SalarySlipGenerator.exe"\r\n'
        'set "SHORTCUT_PATH=%USERPROFILE%\\Desktop\\Salary Slip Generator.lnk"\r\n'
        'set "WORK_DIR=%~dp0"\r\n'
        'if not exist "%EXE_PATH%" (\r\n'
        "    echo [ERROR] SalarySlipGenerator.exe not found in this folder!\r\n"
        "    pause\r\n"
        "    exit /b 1\r\n"
        ")\r\n"
        'powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut(\'%SHORTCUT_PATH%\'); $s.TargetPath=\'%EXE_PATH%\'; $s.WorkingDirectory=\'%WORK_DIR%\'; $s.Save()"\r\n'
        "echo.\r\n"
        "echo ============================================================\r\n"
        "echo SUCCESS! Desktop shortcut Created!\r\n"
        "echo You can now launch the application anytime directly from your Desktop.\r\n"
        "echo ============================================================\r\n"
        "echo.\r\n"
        "pause\r\n"
    )
    shortcut_bat.write_text(shortcut_bat_content, encoding="utf-8")

    # Add Setup_and_Run.bat script inside dist_dir
    setup_run_bat = dist_dir / "Setup_and_Run.bat"
    setup_run_content = (
        "@echo off\r\n"
        'title "Salary Slip Generator - Setup and Launch"\r\n'
        "echo ============================================================\r\n"
        "echo  Salary Slip Generator - Initializing Desktop Shortcut\r\n"
        "echo ============================================================\r\n"
        "echo.\r\n"
        'set "EXE_PATH=%~dp0SalarySlipGenerator.exe"\r\n'
        'set "SHORTCUT_PATH=%USERPROFILE%\\Desktop\\Salary Slip Generator.lnk"\r\n'
        'set "WORK_DIR=%~dp0"\r\n'
        'if not exist "%EXE_PATH%" (\r\n'
        "    echo [ERROR] SalarySlipGenerator.exe not found in this folder!\r\n"
        "    echo Please extract all files from the ZIP archive.\r\n"
        "    pause\r\n"
        "    exit /b 1\r\n"
        ")\r\n"
        'powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -COM WScript.Shell).CreateShortcut(\'%SHORTCUT_PATH%\'); $s.TargetPath=\'%EXE_PATH%\'; $s.WorkingDirectory=\'%WORK_DIR%\'; $s.Save()"\r\n'
        "echo [SUCCESS] Desktop shortcut created successfully on your Desktop!\r\n"
        "echo.\r\n"
        "echo Launching Salary Slip Generator...\r\n"
        'start "" "%EXE_PATH%"\r\n'
    )
    setup_run_bat.write_text(setup_run_content, encoding="utf-8")

    # Add README_INSTRUCTIONS.txt
    readme_file = dist_dir / "README_INSTRUCTIONS.txt"
    readme_content = (
        "============================================================\n"
        " SALARY SLIP GENERATOR - PORTABLE WINDOWS APP\n"
        " Developed by Askin Softech\n"
        "============================================================\n\n"
        "HOW TO SETUP AND RUN:\n"
        "---------------------\n"
        "1. Extract the ZIP package to any folder on your computer or USB Pendrive.\n"
        "2. Open the extracted folder and double-click 'Setup_and_Run.bat' (or 'Create_Desktop_Shortcut.bat').\n"
        "3. A Desktop shortcut named 'Salary Slip Generator' will be created automatically and the application will launch.\n\n"
        "PORTABLE DATA STORAGE:\n"
        "----------------------\n"
        "- You can launch the application anytime using the Desktop shortcut or by double-clicking 'SalarySlipGenerator.exe'.\n"
        "- All your company data, employees, firm details, logos, and generated payslip PDFs are safely stored inside the 'data' subfolder in this directory.\n\n"
        "============================================================\n"
    )
    readme_file.write_text(readme_content, encoding="utf-8")

    # 4. Create Salary_Slip_Generator.zip
    zip_target = project_dir / "Salary_Slip_Generator"
    print(f"\n[4/5] Creating ZIP package at {zip_target}.zip...")
    if (project_dir / "Salary_Slip_Generator.zip").exists():
        (project_dir / "Salary_Slip_Generator.zip").unlink()
    
    shutil.make_archive(str(zip_target), 'zip', str(dist_dir.parent), dist_dir.name)
    print(f"✓ ZIP package created successfully: {zip_target}.zip")

    # 5. Create Desktop Shortcut on current Windows machine if running on NT
    if os.name == "nt":
        try:
            print("\n[5/5] Creating Desktop shortcut...")
            desktop = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
            shortcut_path = desktop / "Salary Slip Generator.lnk"
            target_exe = dist_dir / "SalarySlipGenerator.exe"
            
            ps_script = (
                f"$s = (New-Object -COM WScript.Shell).CreateShortcut('{shortcut_path}'); "
                f"$s.TargetPath = '{target_exe}'; "
                f"$s.WorkingDirectory = '{dist_dir}'; "
                f"$s.IconLocation = '{target_exe},0'; "
                f"$s.Save()"
            )
            subprocess.run(["powershell", "-Command", ps_script], check=False)
            print(f"✓ Desktop shortcut created at: {shortcut_path}")
        except Exception as e:
            print(f"Could not create Desktop shortcut: {e}")

    print("\n" + "=" * 60)
    print(" BUILD & ZIP SUCCESSFUL!")
    print(f" Package: {zip_target}.zip")
    print(" Desktop shortcut & launcher scripts included inside ZIP bundle!")
    print("=" * 60)

if __name__ == "__main__":
    main()
