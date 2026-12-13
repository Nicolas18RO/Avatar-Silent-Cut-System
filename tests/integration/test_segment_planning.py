from pathlib import Path

import pytest

from app.application.services.config_service import ConfigService
from app.application.services.media_validator import MediaValidator
from app.domain.planners.segment_planner import SegmentPlanner
from app.domain.rules.presets import resolve_detection_settings
from app.infrastructure.ffmpeg.silence_detector import SilenceDetector
from tests.media_engine import media_engine_available


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_validate_detect_and_plan_pipeline(sample_mp4: Path) -> None:
    validator = MediaValidator()
    media = validator.validate_and_probe(sample_mp4)

    config = ConfigService().load_defaults()
    settings = resolve_detection_settings(config.to_processing_settings())

    silences = SilenceDetector().detect(media, settings)
    keep = SegmentPlanner().plan(
        media.duration,
        silences,
        pre_margin=settings.pre_margin,
        post_margin=settings.post_margin,
    )

    assert media.duration > 0
    assert isinstance(silences, list)
    assert isinstance(keep, list)
    assert all(interval.end > interval.start for interval in keep)
    total_keep = sum(interval.duration for interval in keep)
    assert total_keep <= media.duration + 0.01
