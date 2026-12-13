import pytest

from app.infrastructure.ffmpeg.progress_parser import parse_progress_chunk, percent_from_out_time


def test_parse_progress_chunk_reads_out_time_and_speed() -> None:
    chunk = """
out_time_ms=2500000
speed=2.5x
progress=continue
"""
    parsed = parse_progress_chunk(chunk)
    assert parsed.out_time_seconds == pytest.approx(2.5)
    assert parsed.speed == pytest.approx(2.5)
    assert parsed.progress_status == "continue"


def test_percent_from_out_time_caps_at_100() -> None:
    assert percent_from_out_time(5.0, 4.0) == 100.0
    assert percent_from_out_time(2.0, 10.0) == pytest.approx(20.0)


def test_percent_from_out_time_handles_missing_value() -> None:
    assert percent_from_out_time(None, 10.0) == 0.0
