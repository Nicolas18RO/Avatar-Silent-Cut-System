# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec resolved from this file's location (no absolute paths)."""

from pathlib import Path

ROOT = Path(SPECPATH).resolve()
ENTRY = ROOT / "app" / "main.py"

REQUIRED_PATHS = (
    ENTRY,
    ROOT / "config" / "defaults.json",
    ROOT / "resources" / "ffmpeg" / "ffmpeg.exe",
    ROOT / "resources" / "ffprobe" / "ffprobe.exe",
    ROOT / "resources" / "icons",
)
missing = [str(path) for path in REQUIRED_PATHS if not path.exists()]
if missing:
    raise SystemExit(
        "Cannot build SilentCut: missing required resources:\n  "
        + "\n  ".join(missing)
    )

datas = [
    (str(ROOT / "config" / "defaults.json"), "config"),
    (str(ROOT / "resources" / "ffmpeg"), "resources/ffmpeg"),
    (str(ROOT / "resources" / "ffprobe"), "resources/ffprobe"),
    (str(ROOT / "resources" / "icons"), "resources/icons"),
]

a = Analysis(
    [str(ENTRY)],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='SilentCut',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SilentCut',
)
