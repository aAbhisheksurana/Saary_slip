import os
import shutil
import zipfile
from pathlib import Path

def main():
    project_dir = Path(__file__).parent.resolve()
    zip_path = project_dir / "Salary_Slip_Generator.zip"
    
    if zip_path.exists():
        zip_path.unlink()

    print("Creating complete, clean Salary_Slip_Generator.zip package...")

    # Files to include at root of package
    include_files = [
        "Setup.bat",
        "setup_windows.bat",
        "run_app.bat",
        "debug_run.bat",
        "Create_Desktop_Shortcut.bat",
        "create_shortcut.py",
        "app_icon.png",
        "app_icon.ico",
        "requirements.txt",
        "migrate_db.py",
        "migrate_advance.py",
        "test_setup.py",
    ]

    include_dirs = [
        "src",
        "data",
        "nunito_fonts",
    ]

    # Ensure README_INSTRUCTIONS.txt is included
    readme_path = project_dir / "README_INSTRUCTIONS.txt"
    if not readme_path.exists():
        readme_content = (
            "============================================================\n"
            " SALARY SLIP GENERATOR - EASY WINDOWS SETUP & LAUNCHER\n"
            " Developed by Askin Softech\n"
            "============================================================\n\n"
            "1. Extract this ZIP file to any folder on your computer.\n"
            "2. Double-click 'Setup.bat'.\n"
            "3. Double-click 'Salary Slip Generator' icon on Desktop!\n\n"
            "============================================================\n"
        )
        readme_path.write_text(readme_content, encoding="utf-8")

    count = 0
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # Add root files under Salary_Slip_Generator folder inside ZIP
        for fname in include_files:
            fpath = project_dir / fname
            if fpath.exists():
                zipf.write(fpath, arcname=f"Salary_Slip_Generator/{fname}")
                print(f"Added: {fname}")
                count += 1

        # Add README
        zipf.write(readme_path, arcname="Salary_Slip_Generator/README_INSTRUCTIONS.txt")
        count += 1

        # Add directories
        for dname in include_dirs:
            dpath = project_dir / dname
            if dpath.exists():
                for root, dirs, files in os.walk(dpath):
                    if "__pycache__" in root or ".git" in root or "venv" in root or "output" in root:
                        continue
                    for file in files:
                        filepath = Path(root) / file
                        rel_path = filepath.relative_to(project_dir)
                        zipf.write(filepath, arcname=f"Salary_Slip_Generator/{rel_path}")
                        count += 1
                print(f"Added directory: {dname}")

    print(f"\nSUCCESS: Created clean {zip_path} ({count} files included)")
    print(f"Size: {zip_path.stat().st_size / (1024*1024):.2f} MB")

if __name__ == "__main__":
    main()
