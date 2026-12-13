from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.application.services.benchmark_runner import (
    STRATEGY_AMF,
    STRATEGY_CPU,
    STRATEGY_NVENC,
    STRATEGY_QSV,
    STRATEGY_STREAM_COPY,
    BenchmarkRunner,
)
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.keep_interval import KeepInterval
from app.domain.models.media_info import MediaInfo
from app.domain.models.processing_settings import ProcessingSettings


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


def test_selection_skips_stream_copy_when_silences_removed(settings: ProcessingSettings) -> None:
    runner = BenchmarkRunner()
    keep = [KeepInterval(start=0.0, end=5.0), KeepInterval(start=6.0, end=10.0)]
    selection, reason = runner._selection_for_strategy(STRATEGY_STREAM_COPY, keep, 10.0)
    assert selection is None
    assert reason is not None


def test_selection_returns_cpu(settings: ProcessingSettings) -> None:
    runner = BenchmarkRunner()
    keep = [KeepInterval(start=0.0, end=5.0)]
    selection, reason = runner._selection_for_strategy(STRATEGY_CPU, keep, 10.0)
    assert selection is not None
    assert reason is None
    assert selection.video_encoder == "libx264"


def test_run_videos_marks_unavailable_strategies_as_skipped(
    tmp_path: Path,
    settings: ProcessingSettings,
) -> None:
    input_file = tmp_path / "clip.mp4"
    input_file.write_bytes(b"\x00")

    media = MediaInfo(
        path=str(input_file),
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )

    runner = BenchmarkRunner()
    runner._validator = MagicMock()
    runner._validator.validate_and_probe.return_value = media
    runner._silence_detector = MagicMock()
    runner._silence_detector.detect.return_value = []
    runner._segment_planner = MagicMock()
    runner._segment_planner.plan.return_value = [KeepInterval(start=0.0, end=10.0)]
    runner._ffmpeg = MagicMock()
    runner._ffmpeg.has_operational_encoder.return_value = False
    runner._ffmpeg.encoder_probe_detail.return_value = "No capable devices found"
    runner._video_encoder = MagicMock()
    runner._video_encoder.encode.return_value = "libx264"
    runner._ffprobe = MagicMock()
    runner._ffprobe.probe.return_value = media

    results = runner.run_videos([input_file], output_dir=tmp_path / "bench", settings=settings)
    strategies = {result.strategy: result for result in results}

    assert strategies[STRATEGY_STREAM_COPY].skipped is False
    assert strategies[STRATEGY_NVENC].skipped is True
    assert "No capable devices found" in (strategies[STRATEGY_NVENC].skip_reason or "")
    assert strategies[STRATEGY_QSV].skipped is True
    assert strategies[STRATEGY_AMF].skipped is True
    assert "No capable devices found" in (strategies[STRATEGY_AMF].skip_reason or "")
    assert strategies[STRATEGY_CPU].skipped is False


def test_run_videos_continues_cpu_after_nvenc_runtime_failure(
    tmp_path: Path,
    settings: ProcessingSettings,
) -> None:
    from app.domain.rules.errors import ProcessingError

    input_file = tmp_path / "clip.mp4"
    input_file.write_bytes(b"\x00")
    media = MediaInfo(
        path=str(input_file),
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )

    runner = BenchmarkRunner()
    runner._validator = MagicMock()
    runner._validator.validate_and_probe.return_value = media
    runner._silence_detector = MagicMock()
    runner._silence_detector.detect.return_value = []
    runner._segment_planner = MagicMock()
    runner._segment_planner.plan.return_value = [
        KeepInterval(start=0.0, end=4.0),
        KeepInterval(start=6.0, end=10.0),
    ]
    runner._ffmpeg = MagicMock()
    runner._ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_nvenc"
    runner._video_encoder = MagicMock()
    runner._video_encoder.encode.side_effect = [
        ProcessingError("Cannot load nvcuda.dll"),
        "libx264",
    ]
    runner._ffprobe = MagicMock()
    runner._ffprobe.probe.return_value = media

    results = runner.run_videos([input_file], output_dir=tmp_path / "bench", settings=settings)
    strategies = {result.strategy: result for result in results}

    assert strategies[STRATEGY_NVENC].skipped is True
    assert "Cannot load nvcuda.dll" in (strategies[STRATEGY_NVENC].skip_reason or "")
    assert strategies[STRATEGY_CPU].skipped is False
    assert strategies[STRATEGY_CPU].encoder == "libx264"


def test_benchmark_keeps_encoded_artifacts(
    tmp_path: Path,
    settings: ProcessingSettings,
) -> None:
    input_file = tmp_path / "clip.mp4"
    input_file.write_bytes(b"\x00")
    media = MediaInfo(
        path=str(input_file),
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )

    runner = BenchmarkRunner()
    runner._validator = MagicMock()
    runner._validator.validate_and_probe.return_value = media
    runner._silence_detector = MagicMock()
    runner._silence_detector.detect.return_value = []
    runner._segment_planner = MagicMock()
    runner._segment_planner.plan.return_value = [KeepInterval(start=0.0, end=10.0)]
    runner._ffmpeg = MagicMock()
    runner._ffmpeg.has_operational_encoder.return_value = False
    runner._ffprobe = MagicMock()
    runner._ffprobe.probe.return_value = media

    def fake_encode(_media, _keep, output, selection, **_kwargs) -> str:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_bytes(b"encoded")
        return selection.video_encoder

    runner._video_encoder = MagicMock()
    runner._video_encoder.encode.side_effect = fake_encode

    results = runner.run_videos([input_file], output_dir=tmp_path / "bench", settings=settings)
    executed = [result for result in results if not result.skipped]

    assert executed
    for result in executed:
        assert Path(result.output_path).exists()
        assert Path(result.output_path).stat().st_size > 0


def test_selection_returns_amf_when_operational(tmp_path: Path) -> None:
    runner = BenchmarkRunner()
    runner._ffmpeg = MagicMock()
    runner._ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_amf"
    runner._ffmpeg.encoder_probe_detail.return_value = None

    keep = [KeepInterval(start=0.0, end=5.0), KeepInterval(start=6.0, end=10.0)]
    selection, reason = runner._selection_for_strategy(STRATEGY_AMF, keep, 10.0)

    assert selection is not None
    assert reason is None
    assert selection.video_encoder == "h264_amf"
    assert selection.mode.value == "amf"


def test_run_videos_continues_cpu_after_amf_runtime_failure(
    tmp_path: Path,
    settings: ProcessingSettings,
) -> None:
    from app.domain.rules.errors import ProcessingError

    input_file = tmp_path / "clip.mp4"
    input_file.write_bytes(b"\x00")
    media = MediaInfo(
        path=str(input_file),
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )

    runner = BenchmarkRunner()
    runner._validator = MagicMock()
    runner._validator.validate_and_probe.return_value = media
    runner._silence_detector = MagicMock()
    runner._silence_detector.detect.return_value = []
    runner._segment_planner = MagicMock()
    runner._segment_planner.plan.return_value = [
        KeepInterval(start=0.0, end=4.0),
        KeepInterval(start=6.0, end=10.0),
    ]
    runner._ffmpeg = MagicMock()
    runner._ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_amf"
    runner._ffmpeg.encoder_probe_detail.return_value = None
    runner._video_encoder = MagicMock()
    runner._video_encoder.encode.side_effect = [
        ProcessingError("DLL amfrt64.dll failed to open"),
        "libx264",
    ]
    runner._ffprobe = MagicMock()
    runner._ffprobe.probe.return_value = media

    results = runner.run_videos([input_file], output_dir=tmp_path / "bench", settings=settings)
    strategies = {result.strategy: result for result in results}

    assert strategies[STRATEGY_NVENC].skipped is True
    assert strategies[STRATEGY_QSV].skipped is True
    assert strategies[STRATEGY_AMF].skipped is True
    assert "amfrt64" in (strategies[STRATEGY_AMF].skip_reason or "")
    assert strategies[STRATEGY_CPU].skipped is False
    assert strategies[STRATEGY_CPU].encoder == "libx264"


def test_selection_returns_qsv_when_operational(tmp_path: Path) -> None:
    runner = BenchmarkRunner()
    runner._ffmpeg = MagicMock()
    runner._ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_qsv"
    runner._ffmpeg.encoder_probe_detail.return_value = None

    keep = [KeepInterval(start=0.0, end=5.0), KeepInterval(start=6.0, end=10.0)]
    selection, reason = runner._selection_for_strategy(STRATEGY_QSV, keep, 10.0)

    assert selection is not None
    assert reason is None
    assert selection.video_encoder == "h264_qsv"
    assert selection.mode.value == "qsv"


def test_run_videos_continues_cpu_after_qsv_runtime_failure(
    tmp_path: Path,
    settings: ProcessingSettings,
) -> None:
    from app.domain.rules.errors import ProcessingError

    input_file = tmp_path / "clip.mp4"
    input_file.write_bytes(b"\x00")
    media = MediaInfo(
        path=str(input_file),
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )

    runner = BenchmarkRunner()
    runner._validator = MagicMock()
    runner._validator.validate_and_probe.return_value = media
    runner._silence_detector = MagicMock()
    runner._silence_detector.detect.return_value = []
    runner._segment_planner = MagicMock()
    runner._segment_planner.plan.return_value = [
        KeepInterval(start=0.0, end=4.0),
        KeepInterval(start=6.0, end=10.0),
    ]
    runner._ffmpeg = MagicMock()
    runner._ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_qsv"
    runner._ffmpeg.encoder_probe_detail.return_value = None
    runner._video_encoder = MagicMock()
    runner._video_encoder.encode.side_effect = [
        ProcessingError("Error initializing an internal MFX session"),
        "libx264",
    ]
    runner._ffprobe = MagicMock()
    runner._ffprobe.probe.return_value = media

    results = runner.run_videos([input_file], output_dir=tmp_path / "bench", settings=settings)
    strategies = {result.strategy: result for result in results}

    assert strategies[STRATEGY_NVENC].skipped is True
    assert strategies[STRATEGY_QSV].skipped is True
    assert "MFX session" in (strategies[STRATEGY_QSV].skip_reason or "")
    assert strategies[STRATEGY_CPU].skipped is False
    assert strategies[STRATEGY_CPU].encoder == "libx264"
