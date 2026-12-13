from pathlib import Path

import pytest

from app.application.services.config_service import ConfigService
from app.application.services.media_validator import MediaValidator
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.processing_settings import ProcessingSettings
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService
from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService
from app.infrastructure.ffmpeg.silence_detector import SilenceDetector
from tests.media_engine import ffmpeg_path, media_engine_available


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_ffprobe_reads_generated_mp4(sample_mp4: Path) -> None:
    service = FFprobeService()
    info = service.probe(sample_mp4)
    assert info.has_audio is True
    assert info.width == 320
    assert info.height == 240
    assert info.duration == pytest.approx(3.0, abs=0.5)


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_media_validator_accepts_generated_mp4(sample_mp4: Path) -> None:
    validator = MediaValidator()
    info = validator.validate_and_probe(sample_mp4)
    assert info.path.endswith("sample.mp4")


@pytest.mark.integration
@pytest.mark.skipif(
    ffmpeg_path() is None,
    reason="FFmpeg not available on PATH",
)
def test_silence_detector_runs_on_generated_mp4(sample_mp4: Path) -> None:
    validator = MediaValidator()
    media = validator.validate_and_probe(sample_mp4)
    config = ConfigService().load_defaults()
    settings = ProcessingSettings(
        silence_threshold_db=config.silence_threshold_db,
        minimum_silence_duration=config.minimum_silence_duration,
        pre_margin=config.pre_margin,
        post_margin=config.post_margin,
        preset=SilencePreset.RECOMMENDED,
        performance_mode=PerformanceMode.BALANCED,
        output_directory=None,
        prevent_sleep=True,
    )
    detector = SilenceDetector()
    intervals = detector.detect(media, settings)
    assert isinstance(intervals, list)


@pytest.mark.integration
@pytest.mark.skipif(ffmpeg_path() is None, reason="FFmpeg not available on PATH")
def test_ffmpeg_lists_encoders() -> None:
    service = FFmpegService()
    encoders = service.available_encoders()
    assert "libx264" in encoders
