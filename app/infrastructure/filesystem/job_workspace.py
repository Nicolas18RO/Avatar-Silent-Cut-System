from __future__ import annotations

import shutil
import tempfile
import time
from pathlib import Path
from uuid import uuid4

_JOB_PREFIX = "job_"
_DEFAULT_MIN_AGE_SECONDS = 5.0


class JobWorkspace:
    def __init__(self, base_dir: Path | None = None) -> None:
        self._base_dir = base_dir
        self.path = self.workspace_root(base_dir) / f"{_JOB_PREFIX}{uuid4().hex}"

    @staticmethod
    def workspace_root(base_dir: Path | None = None) -> Path:
        if base_dir is not None:
            return base_dir
        return Path(tempfile.gettempdir()) / "SilentCut"

    def create(self) -> Path:
        self.path.mkdir(parents=True, exist_ok=True)
        (self.path / "segments").mkdir(exist_ok=True)
        return self.path

    def cleanup(self) -> None:
        if self.path.exists():
            shutil.rmtree(self.path, ignore_errors=True)


def cleanup_abandoned_workspaces(
    base_dir: Path | None = None,
    *,
    min_age_seconds: float = _DEFAULT_MIN_AGE_SECONDS,
) -> int:
    """Remove stale job_* directories left by crashes or interrupted runs."""
    root = JobWorkspace.workspace_root(base_dir)
    if not root.exists():
        return 0

    removed = 0
    now = time.time()
    for entry in root.iterdir():
        if not entry.is_dir() or not entry.name.startswith(_JOB_PREFIX):
            continue
        try:
            age_seconds = now - entry.stat().st_mtime
            if age_seconds < min_age_seconds:
                continue
            shutil.rmtree(entry, ignore_errors=True)
            if not entry.exists():
                removed += 1
        except OSError:
            continue
    return removed
