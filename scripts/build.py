#!/usr/bin/env python3
"""Build SilentCut for Windows with PyInstaller."""

from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "app" / "main.py"
SPEC_FILE = ROOT / "SilentCut.spec"
DIST_DIR = ROOT / "dist" / "SilentCut"
INSTALLER_ISS = ROOT / "scripts" / "installer.iss"
BUILD_DIR = ROOT / "build"

MANDATORY_FILES = (
    ENTRY,
    SPEC_FILE,
    ROOT / "config" / "defaults.json",
    ROOT / "resources" / "ffmpeg" / "ffmpeg.exe",
    ROOT / "resources" / "ffprobe" / "ffprobe.exe",
)
MANDATORY_DIRS = (ROOT / "resources" / "icons",)


def resolve_iscc() -> Path | None:
    """Locate Inno Setup compiler (ISCC.exe)."""
    program_files_x86 = Path(
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    )
    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    candidates = [
        program_files_x86 / "Inno Setup 6" / "ISCC.exe",
        program_files_x86 / "Inno Setup 7" / "ISCC.exe",
        program_files / "Inno Setup 6" / "ISCC.exe",
        program_files / "Inno Setup 7" / "ISCC.exe",
        local_app / "Programs" / "Inno Setup 6" / "ISCC.exe",
        local_app / "Programs" / "Inno Setup 7" / "ISCC.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    found = shutil.which("iscc") or shutil.which("ISCC")
    return Path(found) if found else None


def inno_setup_install_hint() -> str:
    return (
        "Inno Setup no está instalado o ISCC.exe no está en el PATH.\n\n"
        "Instálalo con winget (recomendado):\n"
        "  winget install --id JRSoftware.InnoSetup -e\n\n"
        "O descarga el instalador desde:\n"
        "  https://jrsoftware.org/isinfo.php\n\n"
        "Luego ejecuta:\n"
        "  python scripts/build.py --installer\n"
        "  # o\n"
        f'  "& \'C:\\Program Files (x86)\\Inno Setup 6\\ISCC.exe\'" "{INSTALLER_ISS}"'
    )


def validate_resources() -> None:
    missing = [str(path) for path in MANDATORY_FILES if not path.is_file()]
    missing.extend(str(path) for path in MANDATORY_DIRS if not path.is_dir())
    if missing:
        detail = "\n  ".join(missing)
        msg = (
            "Cannot build SilentCut: the package would be incomplete.\n"
            f"Missing required files/directories:\n  {detail}\n\n"
            "Place ffmpeg.exe and ffprobe.exe in resources/ffmpeg and "
            "resources/ffprobe, then retry."
        )
        raise FileNotFoundError(msg)


def _bundle_root() -> Path:
    internal = DIST_DIR / "_internal"
    return internal if internal.is_dir() else DIST_DIR


def verify_bundle() -> None:
    exe = DIST_DIR / "SilentCut.exe"
    if not exe.is_file():
        msg = f"Built executable not found: {exe}"
        raise FileNotFoundError(msg)

    bundle = _bundle_root()
    expected = (
        bundle / "config" / "defaults.json",
        bundle / "resources" / "ffmpeg" / "ffmpeg.exe",
        bundle / "resources" / "ffprobe" / "ffprobe.exe",
    )
    missing = [str(path) for path in expected if not path.is_file()]
    if missing:
        detail = "\n  ".join(missing)
        msg = (
            "Build finished but the bundle is incomplete.\n"
            f"Missing packaged files:\n  {detail}"
        )
        raise FileNotFoundError(msg)


def run_pyinstaller() -> None:
    if importlib.util.find_spec("PyInstaller") is None:
        msg = "PyInstaller not found. Install with: pip install pyinstaller"
        raise RuntimeError(msg)

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        str(SPEC_FILE),
    ]
    print("Running:", " ".join(command))
    subprocess.run(command, cwd=ROOT, check=True)
    verify_bundle()


def create_shortcut() -> Path:
    from app.infrastructure.windows.shortcut import create_desktop_shortcut

    exe = DIST_DIR / "SilentCut.exe"
    if not exe.exists():
        msg = f"Built executable not found: {exe}"
        raise FileNotFoundError(msg)
    shortcut = create_desktop_shortcut(target_exe=exe)
    print(f"Desktop shortcut: {shortcut}")
    return shortcut


def run_installer() -> Path:
    if not DIST_DIR.exists():
        msg = f"PyInstaller output missing. Run build first: {DIST_DIR}"
        raise FileNotFoundError(msg)
    if not INSTALLER_ISS.exists():
        msg = f"Installer script not found: {INSTALLER_ISS}"
        raise FileNotFoundError(msg)

    iscc = resolve_iscc()
    if iscc is None:
        raise RuntimeError(inno_setup_install_hint())

    command = [str(iscc), str(INSTALLER_ISS)]
    print("Running:", " ".join(command))
    subprocess.run(command, cwd=ROOT, check=True)
    output = ROOT / "dist" / "SilentCut_Setup.exe"
    if not output.exists():
        msg = f"Installer was not produced at expected path: {output}"
        raise FileNotFoundError(msg)
    print(f"Installer output: {output}")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description="Build SilentCut Windows bundle")
    parser.add_argument(
        "--shortcut",
        action="store_true",
        help="Create a desktop shortcut after build (Windows only)",
    )
    parser.add_argument(
        "--installer",
        action="store_true",
        help="Compile SilentCut_Setup.exe with Inno Setup (requires ISCC)",
    )
    parser.add_argument(
        "--installer-only",
        action="store_true",
        help="Skip PyInstaller and only compile the Inno Setup installer",
    )
    args = parser.parse_args()

    if platform.system() != "Windows":
        print("Warning: packaging target is Windows; continuing anyway.", file=sys.stderr)

    if not args.installer_only:
        try:
            validate_resources()
            run_pyinstaller()
        except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(f"Build output: {DIST_DIR}")

    if args.shortcut:
        if platform.system() != "Windows":
            print("--shortcut ignored: requires Windows", file=sys.stderr)
        else:
            create_shortcut()

    if args.installer or args.installer_only:
        try:
            verify_bundle()
            run_installer()
        except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
    elif not args.installer_only:
        print("Tip: install Inno Setup, then run: python scripts/build.py --installer")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
