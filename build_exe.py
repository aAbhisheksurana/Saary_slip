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
        "--collect-all", "sqlalchemy",
        "--collect-all", "pandas",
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

    # 3. Locate build folder and create launcher script
    dist_dir = project_dir / "dist" / "SalarySlipGenerator"
    dist_exe = dist_dir / ("SalarySlipGenerator.exe" if os.name == "nt" else "SalarySlipGenerator")

    if not dist_exe.exists():
        print(f"\n[ERROR] Compiled executable not found at {dist_exe}!")
        input("\nPress Enter to exit...")
        sys.exit(1)

    print(f"\n[3/4] Successfully created executable at:\n      {dist_exe}")

    # Add quick launcher bat file inside dist_dir for Windows
    launch_bat = dist_dir / "run_app.bat"
    launch_bat.write_text('@echo off\nstart "" "%~dp0SalarySlipGenerator.exe"\n', encoding="utf-8")

    # 4. Create Salary_Slip_Generator.zip
    zip_target = project_dir / "Salary_Slip_Generator"
    print(f"\n[4/4] Creating ZIP package at {zip_target}.zip...")
    if (project_dir / "Salary_Slip_Generator.zip").exists():
        (project_dir / "Salary_Slip_Generator.zip").unlink()
    
    shutil.make_archive(str(zip_target), 'zip', str(dist_dir.parent), dist_dir.name)
    print(f"✓ ZIP package created successfully: {zip_target}.zip")

    # 5. Create Desktop Shortcut on Windows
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
    print(" Desktop shortcut created! You can launch the app directly from your Desktop.")
    print("=" * 60)

if __name__ == "__main__":
    main()
