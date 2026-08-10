import os
import sys
import subprocess
from pathlib import Path

def create_shortcut():
    project_dir = Path(__file__).parent.resolve()
    main_py = project_dir / "src" / "main.py"
    icon_path = project_dir / "app_icon.ico"
    venv_pythonw = project_dir / "venv" / "Scripts" / "pythonw.exe"
    venv_python = project_dir / "venv" / "Scripts" / "python.exe"
    
    target_exe = venv_pythonw if venv_pythonw.exists() else venv_python
    
    desktop_paths = []
    
    # Method 1: PowerShell GetFolderPath
    try:
        cmd = ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode == 0 and res.stdout.strip():
            desktop_paths.append(Path(res.stdout.strip()))
    except Exception:
        pass
        
    # Method 2: Standard UserProfile & OneDrive Desktop
    user_profile_str = os.environ.get("USERPROFILE", "")
    if user_profile_str:
        user_profile = Path(user_profile_str)
        desktop_paths.append(user_profile / "Desktop")
        desktop_paths.append(user_profile / "OneDrive" / "Desktop")
    
    # Deduplicate and filter existing directories
    valid_desktops = []
    for p in desktop_paths:
        if p.exists() and p not in valid_desktops:
            valid_desktops.append(p)
            
    if not valid_desktops:
        print("[WARNING] Could not find valid Desktop directory.")
        return False
        
    success = False
    for desktop in valid_desktops:
        shortcut_file = desktop / "Salary Slip Generator.lnk"
        ps_command = (
            f"$wsh = New-Object -ComObject WScript.Shell; "
            f"$s = $wsh.CreateShortcut('{shortcut_file}'); "
            f"$s.TargetPath = '{target_exe}'; "
            f"$s.Arguments = '\"{main_py}\"'; "
            f"$s.WorkingDirectory = '{project_dir}'; "
            f"if (Test-Path '{icon_path}') {{ $s.IconLocation = '{icon_path}' }}; "
            f"$s.Save()"
        )
        try:
            cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_command]
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if res.returncode == 0:
                print(f"[SUCCESS] Desktop shortcut created at: {shortcut_file}")
                success = True
            else:
                print(f"[WARNING] PowerShell shortcut creation output: {res.stderr}")
        except Exception as e:
            print(f"[WARNING] Failed creating shortcut at {shortcut_file}: {e}")
            
    return success

if __name__ == "__main__":
    create_shortcut()
