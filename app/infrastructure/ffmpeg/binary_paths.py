from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _executable_name(base: str) -> str:
    return f"{base}.exe" if sys.platform == "win32" else base


def _resource_search_roots() -> list[Path]:
    roots: list[Path] = []
    seen: set[str] = set()

    def _add(path: Path) -> None:
        key = str(path.resolve())
        if key not in seen:
            seen.add(key)
            roots.append(path)

    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            _add(Path(meipass))
        _add(Path(sys.executable).resolve().parent)
        _add(Path(sys.executable).resolve().parent / "_internal")

    _add(project_root())
    return roots


def _bundled_binary(base: str, folder: str) -> Path | None:
    executable = _executable_name(base)
    for root in _resource_search_roots():
        candidate = root / "resources" / folder / executable
        if candidate.is_file():
            return candidate
    return None


def resolve_ffmpeg_path() -> Path:
    override = os.environ.get("SILENTCUT_FFMPEG_PATH")
    if override:
        path = Path(override)
        if path.is_file():
            return path
        msg = f"SILENTCUT_FFMPEG_PATH does not point to a file: {override}"
        raise FileNotFoundError(msg)

    bundled = _bundled_binary("ffmpeg", "ffmpeg")
    if bundled is not None:
        return bundled

    system = shutil.which("ffmpeg")
    if system:
        return Path(system)

    msg = "FFmpeg not found in bundled resources or system PATH"
    raise FileNotFoundError(msg)


def resolve_ffprobe_path() -> Path:
    override = os.environ.get("SILENTCUT_FFPROBE_PATH")
    if override:
        path = Path(override)
        if path.is_file():
            return path
        msg = f"SILENTCUT_FFPROBE_PATH does not point to a file: {override}"
        raise FileNotFoundError(msg)

    bundled = _bundled_binary("ffprobe", "ffprobe")
    if bundled is not None:
        return bundled

    system = shutil.which("ffprobe")
    if system:
        return Path(system)

    msg = "FFprobe not found in bundled resources or system PATH"
    raise FileNotFoundError(msg)
