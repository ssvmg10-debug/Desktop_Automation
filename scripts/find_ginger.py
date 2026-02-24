"""Find Ginger by Amdocs executable on Windows."""
import os
import sys
from pathlib import Path

def find_ginger_exe() -> str | None:
    # 1. Settings / env
    try:
        from backend.services.settings_store import load_settings
        path = load_settings().get("desktop_app_path")
        if path and Path(path).exists():
            return path
    except Exception:
        pass
    env_path = os.environ.get("GINGER_EXE")
    if env_path and Path(env_path).exists():
        return env_path

    # 2. Common install locations
    roots = [
        Path(os.environ.get("ProgramFiles", "C:\\Program Files")),
        Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")),
        Path.home() / "AppData" / "Local",
    ]
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*.exe"):
            try:
                if "ginger" in path.name.lower() and "unins" not in path.name.lower():
                    return str(path)
            except (OSError, PermissionError):
                continue
    return None

if __name__ == "__main__":
    exe = find_ginger_exe()
    if exe:
        print(exe)
    else:
        print("Ginger exe not found. Set GINGER_EXE or desktop_app_path in Settings.", file=sys.stderr)
        sys.exit(1)
