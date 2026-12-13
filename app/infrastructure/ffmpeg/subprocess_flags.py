from __future__ import annotations

import subprocess
import sys


def subprocess_creationflags() -> int:
    """Windows: hide console window for child processes without losing pipes."""
    if sys.platform == "win32":
        return subprocess.CREATE_NO_WINDOW
    return 0
