from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.media_engine import ffmpeg_path, media_engine_available


@pytest.fixture
def ffmpeg_available() -> bool:
    return media_engine_available()


@pytest.fixture
def sample_mp4(tmp_path: Path) -> Path:
    ffmpeg = ffmpeg_path()
    if ffmpeg is None:
        pytest.skip("FFmpeg is not available (bundled or PATH)")
    output = tmp_path / "sample.mp4"
    command = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "testsrc=duration=3:size=320x240:rate=30",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:duration=3",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        str(output),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        pytest.skip(f"Could not generate sample MP4: {completed.stderr}")
    return output


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "integration: tests that require FFmpeg/FFprobe on PATH",
    )
    config.addinivalue_line(
        "markers",
        "stress: repeated or slow processing tests",
    )
