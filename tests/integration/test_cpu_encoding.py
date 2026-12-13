"""CPU encoding integration test using synthetic media and bundled FFmpeg."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.enums.performance_mode import PerformanceMode
from app.domain.models.keep_interval import KeepInterval
from app.domain.rules.encoding_params import selection_for_cpu
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService
from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService
from app.infrastructure.ffmpeg.video_encoder import VideoEncoder
from tests.media_engine import ffmpeg_path, ffprobe_path

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        ffmpeg_path() is None or ffprobe_path() is None,
        reason="FFmpeg/FFprobe not available (bundled or PATH)",
    ),
]


def test_cpu_encoding_produces_valid_mp4(sample_mp4: Path, tmp_path: Path) -> None:
    media = FFprobeService().probe(sample_mp4)
    output = tmp_path / "cpu_output.mp4"
    keep = [
        KeepInterval(start=0.0, end=1.0),
        KeepInterval(start=2.0, end=3.0),
    ]

    label = VideoEncoder(FFmpegService()).encode(
        media,
        keep,
        output,
        selection_for_cpu(PerformanceMode.BALANCED),
    )

    assert label == "libx264"
    assert output.is_file()
    assert output.stat().st_size > 0

    encoded = FFprobeService().probe(output)
    assert encoded.has_audio is True
    assert encoded.duration == pytest.approx(2.0, abs=0.35)


def test_operational_encoder_check_accepts_libx264() -> None:
    service = FFmpegService()
    assert service.has_operational_encoder("libx264") is True
