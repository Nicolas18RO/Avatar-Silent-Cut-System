import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

requires_bundled_media = pytest.mark.skipif(
    not (ROOT / "resources" / "ffmpeg" / "ffmpeg.exe").is_file()
    or not (ROOT / "resources" / "ffprobe" / "ffprobe.exe").is_file(),
    reason="Bundled FFmpeg/FFprobe are intentionally not tracked; build tests need local binaries",
)


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_spec_has_no_machine_specific_paths() -> None:
    spec = _read("SilentCut.spec")
    lowered = spec.lower()
    assert "c:/users" not in lowered
    assert "c:\\users" not in lowered
    assert "nicor" not in lowered
    assert "SPECPATH" in spec


def test_spec_includes_required_resources() -> None:
    spec = _read("SilentCut.spec")
    assert 'config" / "defaults.json' in spec
    assert 'resources" / "ffmpeg"' in spec
    assert 'resources" / "ffprobe"' in spec
    assert 'resources" / "icons"' in spec


def test_build_script_uses_spec_and_fails_on_missing_resources() -> None:
    script = _read("scripts/build.py")
    assert "SPEC_FILE" in script
    assert "validate_resources" in script
    assert "verify_bundle" in script
    assert "resources" in script
    assert "ffmpeg.exe" in script
    assert "ffprobe.exe" in script
    assert "runtime will fall back to PATH" not in script


@requires_bundled_media
def test_build_validate_resources_passes_in_repository() -> None:
    spec = importlib.util.spec_from_file_location(
        "silentcut_build",
        ROOT / "scripts" / "build.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.validate_resources()


def test_installer_paths_are_relative_to_script() -> None:
    installer = _read("scripts/installer.iss")
    assert "Source: \"..\\dist\\SilentCut\\*\"" in installer
    assert "OutputDir=..\\dist" in installer
    assert "C:\\\\Users" not in installer
    assert "ArchitecturesInstallIn64BitMode=x64compatible" in installer


@requires_bundled_media
def test_bundled_binaries_exist_in_resources() -> None:
    assert (ROOT / "resources" / "ffmpeg" / "ffmpeg.exe").is_file()
    assert (ROOT / "resources" / "ffprobe" / "ffprobe.exe").is_file()
    assert (ROOT / "config" / "defaults.json").is_file()
