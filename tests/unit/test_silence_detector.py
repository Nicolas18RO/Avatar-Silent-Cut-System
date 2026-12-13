from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.media_info import MediaInfo
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.rules.errors import ProcessingError
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService
from app.infrastructure.ffmpeg.silence_detector import SilenceDetector
from app.infrastructure.ffmpeg.subprocess_runner import ProcessResult


@pytest.fixture
def settings() -> ProcessingSettings:
    return ProcessingSettings(
        silence_threshold_db=-30.0,
        minimum_silence_duration=0.5,
        pre_margin=0.1,
        post_margin=0.1,
        preset=SilencePreset.RECOMMENDED,
        performance_mode=PerformanceMode.BALANCED,
        output_directory=None,
        prevent_sleep=True,
    )


@pytest.fixture
def media_info(tmp_path: Path) -> MediaInfo:
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"\x00")
    return MediaInfo(
        path=str(video),
        duration=30.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )


def test_detect_parses_silence_intervals(
    media_info: MediaInfo,
    settings: ProcessingSettings,
) -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.run.return_value = ProcessResult(
        returncode=0,
        stdout="",
        stderr="""
[silencedetect @ 0x1] silence_start: 1.0
[silencedetect @ 0x1] silence_end: 2.0 | silence_duration: 1.0
""",
    )
    detector = SilenceDetector(ffmpeg_service=ffmpeg)
    intervals = detector.detect(media_info, settings)
    assert len(intervals) == 1
    assert intervals[0].start == pytest.approx(1.0)
    assert intervals[0].end == pytest.approx(2.0)
    assert intervals[0].duration == pytest.approx(1.0)

    args = ffmpeg.run.call_args[0][0]
    assert "-af" in args
    af_index = args.index("-af")
    assert "silencedetect=noise=-30.0dB:d=0.5" in args[af_index + 1]
    assert args[args.index("-map") + 1] == "0:a:0"


def test_detect_requires_audio(settings: ProcessingSettings, tmp_path: Path) -> None:
    video = tmp_path / "silent.mp4"
    video.write_bytes(b"\x00")
    media = MediaInfo(
        path=str(video),
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec=None,
        has_audio=False,
    )
    detector = SilenceDetector(ffmpeg_service=MagicMock(spec=FFmpegService))
    with pytest.raises(ProcessingError, match="audio track"):
        detector.detect(media, settings)
