"""Locate FFmpeg/FFprobe for tests, preferring the bundled binaries."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]


def _executable(name: str, folder: str) -> str | None:
    suffix = ".exe" if sys.platform == "win32" else ""
    bundled = _ROOT / "resources" / folder / f"{name}{suffix}"
    if bundled.is_file():
        return str(bundled)
    return shutil.which(name)


def ffmpeg_path() -> str | None:
    return _executable("ffmpeg", "ffmpeg")


def ffprobe_path() -> str | None:
    return _executable("ffprobe", "ffprobe")


def media_engine_available() -> bool:
    return ffmpeg_path() is not None and ffprobe_path() is not None
