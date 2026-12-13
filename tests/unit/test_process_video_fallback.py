from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.application.use_cases.process_video import ProcessVideoUseCase
from app.domain.enums.encoder_mode import EncoderMode
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.keep_interval import KeepInterval
from app.domain.models.media_info import MediaInfo
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.rules.encoding_params import (
    selection_for_amf,
    selection_for_cpu,
    selection_for_nvenc,
    selection_for_qsv,
    selection_for_stream_copy,
)
from app.domain.rules.errors import CancellationError, ProcessingError


def _settings() -> ProcessingSettings:
    return ProcessingSettings(
        silence_threshold_db=-30.0,
        minimum_silence_duration=0.5,
        pre_margin=0.1,
        post_margin=0.1,
        preset=SilencePreset.RECOMMENDED,
        performance_mode=PerformanceMode.BALANCED,
        output_directory=None,
        prevent_sleep=False,
    )


def _build_use_case(tmp_path: Path) -> tuple[ProcessVideoUseCase, MagicMock, MagicMock, MagicMock]:
    media = MediaInfo(
        path=str(tmp_path / "input.mp4"),
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )

    validator = MagicMock()
    validator.validate_and_probe.return_value = media

    detector = MagicMock()
    detector.detect.return_value = []

    planner = MagicMock()
    planner.plan.return_value = [KeepInterval(start=0.0, end=10.0)]

    strategy = MagicMock()
    strategy.select.return_value = selection_for_nvenc(PerformanceMode.BALANCED)
    strategy.fallback_selection.return_value = selection_for_cpu(PerformanceMode.BALANCED)

    video_encoder = MagicMock()
    video_encoder.move_output.return_value = None

    output_service = MagicMock()
    output_service.resolve_output_path.return_value = tmp_path / "output.mp4"

    ffmpeg = MagicMock()

    use_case = ProcessVideoUseCase(
        validator=validator,
        silence_detector=detector,
        segment_planner=planner,
        encoder_strategy=strategy,
        video_encoder=video_encoder,
        output_service=output_service,
        ffmpeg_service=ffmpeg,
    )
    return use_case, video_encoder, strategy, ffmpeg


def test_nvenc_failure_falls_back_to_cpu(tmp_path: Path) -> None:
    use_case, video_encoder, _strategy, ffmpeg = _build_use_case(tmp_path)
    video_encoder.encode.side_effect = [ProcessingError("nvenc init failed"), None]

    with patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0):
        result = use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 2
    first_selection = video_encoder.encode.call_args_list[0].args[3]
    second_selection = video_encoder.encode.call_args_list[1].args[3]
    assert first_selection.mode is EncoderMode.NVENC
    assert second_selection.mode is EncoderMode.CPU
    assert second_selection == selection_for_cpu(PerformanceMode.BALANCED)
    assert result.encoder == "libx264"
    assert result.encoder_fallback_reason == "nvenc init failed"
    ffmpeg.mark_encoder_unusable.assert_called_once_with(
        "h264_nvenc",
        "nvenc init failed",
    )


def test_cpu_failure_is_not_retried(tmp_path: Path) -> None:
    use_case, video_encoder, _strategy, _ffmpeg = _build_use_case(tmp_path)
    _strategy.select.return_value = selection_for_cpu(PerformanceMode.BALANCED)
    video_encoder.encode.side_effect = ProcessingError("cpu failed")

    with (
        patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0),
        pytest.raises(ProcessingError, match="cpu failed"),
    ):
        use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 1


def test_cancellation_during_nvenc_is_not_retried(tmp_path: Path) -> None:
    use_case, video_encoder, _strategy, ffmpeg = _build_use_case(tmp_path)
    video_encoder.encode.side_effect = CancellationError("cancelled")

    with (
        patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0),
        pytest.raises(CancellationError),
    ):
        use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 1
    ffmpeg.mark_encoder_unusable.assert_not_called()


def test_partial_temp_output_is_removed_before_retry(tmp_path: Path) -> None:
    use_case, video_encoder, _strategy, _ffmpeg = _build_use_case(tmp_path)
    seen: list[bool] = []

    def fake_encode(_media, _keep, output_path, selection, **_kwargs):
        seen.append(Path(output_path).exists())
        Path(output_path).write_bytes(b"partial")
        if selection.mode is EncoderMode.NVENC:
            raise ProcessingError("nvenc failed")
        return "libx264"

    video_encoder.encode.side_effect = fake_encode

    with patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0):
        use_case.execute(tmp_path / "input.mp4", _settings())

    assert seen == [False, False]


def test_cpu_failure_after_fallback_surfaces_real_error(tmp_path: Path) -> None:
    use_case, video_encoder, _strategy, _ffmpeg = _build_use_case(tmp_path)
    video_encoder.encode.side_effect = [
        ProcessingError("nvenc failed"),
        ProcessingError("cpu failed"),
    ]

    with (
        patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0),
        pytest.raises(ProcessingError, match="cpu failed"),
    ):
        use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 2


def test_qsv_failure_falls_back_to_cpu_reencode(tmp_path: Path) -> None:
    use_case, video_encoder, strategy, ffmpeg = _build_use_case(tmp_path)
    strategy.select.return_value = selection_for_qsv(PerformanceMode.BALANCED)
    video_encoder.encode.side_effect = [ProcessingError("MFX session failed"), None]

    with patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0):
        result = use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 2
    assert video_encoder.encode.call_args_list[1].args[3].mode is EncoderMode.CPU
    assert result.encoder == "libx264"
    assert result.encoder_fallback_reason == "MFX session failed"
    ffmpeg.mark_encoder_unusable.assert_called_once_with("h264_qsv", "MFX session failed")


def test_amf_failure_falls_back_to_cpu_reencode(tmp_path: Path) -> None:
    use_case, video_encoder, strategy, ffmpeg = _build_use_case(tmp_path)
    strategy.select.return_value = selection_for_amf(PerformanceMode.BALANCED)
    video_encoder.encode.side_effect = [
        ProcessingError("DLL amfrt64.dll failed to open"),
        None,
    ]

    with patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0):
        result = use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 2
    assert video_encoder.encode.call_args_list[1].args[3].mode is EncoderMode.CPU
    assert result.encoder == "libx264"
    assert "amfrt64" in (result.encoder_fallback_reason or "")
    ffmpeg.mark_encoder_unusable.assert_called_once_with(
        "h264_amf",
        "DLL amfrt64.dll failed to open",
    )


def test_hardware_failure_tries_next_operational_hardware(tmp_path: Path) -> None:
    use_case, video_encoder, strategy, ffmpeg = _build_use_case(tmp_path)
    strategy.fallback_selection.return_value = selection_for_qsv(
        PerformanceMode.BALANCED
    )
    video_encoder.encode.side_effect = [ProcessingError("nvenc failed"), None]

    with patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0):
        result = use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 2
    assert video_encoder.encode.call_args_list[1].args[3].mode is EncoderMode.QSV
    assert result.encoder == "h264_qsv"
    ffmpeg.mark_encoder_unusable.assert_called_once_with("h264_nvenc", "nvenc failed")


def test_two_hardware_failures_then_cpu(tmp_path: Path) -> None:
    use_case, video_encoder, strategy, ffmpeg = _build_use_case(tmp_path)
    strategy.fallback_selection.side_effect = [
        selection_for_qsv(PerformanceMode.BALANCED),
        selection_for_cpu(PerformanceMode.BALANCED),
    ]
    video_encoder.encode.side_effect = [
        ProcessingError("nvenc failed"),
        ProcessingError("qsv failed"),
        None,
    ]

    with patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0):
        result = use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 3
    assert video_encoder.encode.call_args_list[2].args[3].mode is EncoderMode.CPU
    assert result.encoder == "libx264"
    assert ffmpeg.mark_encoder_unusable.call_count == 2


def test_stream_copy_failure_falls_back_to_cpu_reencode(tmp_path: Path) -> None:
    use_case, video_encoder, strategy, _ffmpeg = _build_use_case(tmp_path)
    strategy.select.return_value = selection_for_stream_copy()
    video_encoder.encode.side_effect = [ProcessingError("incompatible audio"), None]

    with patch.object(ProcessVideoUseCase, "_probe_duration", return_value=10.0):
        result = use_case.execute(tmp_path / "input.mp4", _settings())

    assert video_encoder.encode.call_count == 2
    assert video_encoder.encode.call_args_list[1].args[3].mode is EncoderMode.CPU
    assert result.encoder == "libx264"
    assert result.encoder_fallback_reason == "incompatible audio"


def test_invalid_temp_container_is_not_moved(tmp_path: Path) -> None:
    use_case, video_encoder, _strategy, _ffmpeg = _build_use_case(tmp_path)

    with (
        patch.object(
            ProcessVideoUseCase,
            "_probe_duration",
            side_effect=ProcessingError("FFprobe failed: invalid container"),
        ),
        pytest.raises(ProcessingError, match="invalid container"),
    ):
        use_case.execute(tmp_path / "input.mp4", _settings())

    video_encoder.move_output.assert_not_called()
