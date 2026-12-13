from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def create_desktop_shortcut(*, target_exe: Path, shortcut_name: str = "SilentCut") -> Path:
    """Create a .lnk on the user desktop pointing to target_exe."""
    if sys.platform != "win32":
        msg = "Desktop shortcuts are only supported on Windows"
        raise OSError(msg)

    desktop = Path.home() / "Desktop"
    desktop.mkdir(parents=True, exist_ok=True)
    shortcut_path = desktop / f"{shortcut_name}.lnk"
    workdir = str(target_exe.parent)
    target = str(target_exe.resolve())

    ps_script = (
        "$shell = New-Object -ComObject WScript.Shell; "
        f"$link = $shell.CreateShortcut('{shortcut_path}'); "
        f"$link.TargetPath = '{target}'; "
        f"$link.WorkingDirectory = '{workdir}'; "
        f"$link.Description = '{shortcut_name}'; "
        "$link.Save()"
    )
    completed = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "unknown error"
        msg = f"Could not create desktop shortcut: {detail}"
        raise RuntimeError(msg)
    return shortcut_path
