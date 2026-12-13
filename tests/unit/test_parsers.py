from pathlib import Path

import pytest

from app.infrastructure.ffmpeg.parsers import parse_ffprobe_json, parse_silencedetect_output


@pytest.fixture
def sample_ffprobe_json() -> str:
    return Path("tests/fixtures/ffprobe_sample.json").read_text(encoding="utf-8")


def test_parse_ffprobe_json(sample_ffprobe_json: str) -> None:
    info = parse_ffprobe_json(sample_ffprobe_json, "C:/videos/sample.mp4")
    assert info.width == 1920
    assert info.height == 1080
    assert info.duration == pytest.approx(120.5)
    assert info.has_audio is True
    assert info.video_codec == "h264"
    assert info.audio_codec == "aac"
    assert info.fps == pytest.approx(30000 / 1001, rel=1e-3)


def test_parse_silencedetect_output_pairs() -> None:
    stderr = """
[silencedetect @ 0x1] silence_start: 2.5
[silencedetect @ 0x1] silence_end: 4.0 | silence_duration: 1.5
[silencedetect @ 0x1] silence_start: 10.0
[silencedetect @ 0x1] silence_end: 12.5 | silence_duration: 2.5
"""
    pairs = parse_silencedetect_output(stderr)
    assert pairs == [(2.5, 4.0), (10.0, 12.5)]


def test_parse_silencedetect_output_empty() -> None:
    assert parse_silencedetect_output("") == []
