import pytest

from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.keep_interval import KeepInterval
from app.domain.models.media_info import MediaInfo
from app.domain.models.processing_result import ProcessingResult
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.models.silence_interval import SilenceInterval


def test_media_info_creation() -> None:
    info = MediaInfo(
        path="C:/videos/sample.mp4",
        duration=120.0,
        width=1920,
        height=1080,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )
    assert info.has_audio is True
    assert info.fps == 30.0


def test_silence_interval_rejects_invalid_range() -> None:
    with pytest.raises(ValueError, match="end must be >= start"):
        SilenceInterval(start=5.0, end=4.0, duration=1.0)


def test_keep_interval_duration_property() -> None:
    interval = KeepInterval(start=1.0, end=4.5)
    assert interval.duration == pytest.approx(3.5)


def test_processing_settings_round_trip_fields() -> None:
    settings = ProcessingSettings(
        silence_threshold_db=-30.0,
        minimum_silence_duration=0.5,
        pre_margin=0.1,
        post_margin=0.1,
        preset=SilencePreset.RECOMMENDED,
        performance_mode=PerformanceMode.BALANCED,
        output_directory=None,
        prevent_sleep=True,
    )
    assert settings.preset is SilencePreset.RECOMMENDED


def test_processing_result_rejects_negative_duration() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        ProcessingResult(
            input_path="in.mp4",
            output_path="out.mp4",
            original_duration=-1.0,
            final_duration=10.0,
            removed_duration=0.0,
            processing_time=1.0,
            encoder="libx264",
        )


def test_models_are_immutable() -> None:
    info = MediaInfo(
        path="x.mp4",
        duration=1.0,
        width=640,
        height=360,
        fps=24.0,
        video_codec="h264",
        audio_codec=None,
        has_audio=False,
    )
    with pytest.raises(AttributeError):
        info.duration = 2.0  # type: ignore[misc]
