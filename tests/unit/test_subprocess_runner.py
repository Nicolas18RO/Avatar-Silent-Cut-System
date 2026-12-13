from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.infrastructure.ffmpeg.binary_paths import resolve_ffmpeg_path, resolve_ffprobe_path
from app.infrastructure.ffmpeg.subprocess_flags import subprocess_creationflags
from app.infrastructure.ffmpeg.subprocess_runner import SubprocessRunner


def test_subprocess_creationflags_on_windows() -> None:
    with patch("app.infrastructure.ffmpeg.subprocess_flags.sys.platform", "win32"):
        import subprocess

        assert subprocess_creationflags() == subprocess.CREATE_NO_WINDOW


def test_subprocess_creationflags_off_windows() -> None:
    with patch("app.infrastructure.ffmpeg.subprocess_flags.sys.platform", "linux"):
        assert subprocess_creationflags() == 0


def test_subprocess_runner_passes_creationflags_on_windows() -> None:
    runner = SubprocessRunner()
    with (
        patch("app.infrastructure.ffmpeg.subprocess_runner.subprocess.run") as run_mock,
        patch(
            "app.infrastructure.ffmpeg.subprocess_runner.subprocess_creationflags",
            return_value=0x08000000,
        ),
    ):
        run_mock.return_value = MagicMock(returncode=0, stdout="", stderr="")
        runner.run(["ffmpeg", "-version"])
        _, kwargs = run_mock.call_args
        assert kwargs["creationflags"] == 0x08000000


def test_subprocess_runner_popen_passes_creationflags_on_windows() -> None:
    runner = SubprocessRunner()
    process = MagicMock()
    process.stdout.readline.side_effect = ["line\n", ""]
    process.poll.return_value = 0
    process.wait.return_value = 0
    process.stderr = MagicMock(read=MagicMock(return_value=""))

    with (
        patch(
            "app.infrastructure.ffmpeg.subprocess_runner.subprocess.Popen",
            return_value=process,
        ) as popen_mock,
        patch(
            "app.infrastructure.ffmpeg.subprocess_runner.subprocess_creationflags",
            return_value=0x08000000,
        ),
    ):
        runner.run(
            ["ffmpeg", "-progress", "pipe:1", "-i", "in.mp4"],
            on_stdout_line=lambda _: None,
        )
        _, kwargs = popen_mock.call_args
        assert kwargs["creationflags"] == 0x08000000


def test_resolve_ffmpeg_prefers_meipass_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bundle_root = tmp_path / "bundle"
    ffmpeg_dir = bundle_root / "resources" / "ffmpeg"
    ffmpeg_dir.mkdir(parents=True)
    bundled = ffmpeg_dir / "ffmpeg.exe"
    bundled.write_bytes(b"fake")

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(bundle_root), raising=False)
    monkeypatch.delenv("SILENTCUT_FFMPEG_PATH", raising=False)
    monkeypatch.setattr(
        "app.infrastructure.ffmpeg.binary_paths.shutil.which",
        lambda _name: r"C:\ffmpeg\bin\ffmpeg.exe",
    )

    assert resolve_ffmpeg_path() == bundled


def test_resolve_ffprobe_prefers_meipass_bundle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bundle_root = tmp_path / "bundle"
    ffprobe_dir = bundle_root / "resources" / "ffprobe"
    ffprobe_dir.mkdir(parents=True)
    bundled = ffprobe_dir / "ffprobe.exe"
    bundled.write_bytes(b"fake")

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(bundle_root), raising=False)
    monkeypatch.delenv("SILENTCUT_FFPROBE_PATH", raising=False)
    monkeypatch.setattr(
        "app.infrastructure.ffmpeg.binary_paths.shutil.which",
        lambda _name: r"C:\ffmpeg\bin\ffprobe.exe",
    )

    assert resolve_ffprobe_path() == bundled
