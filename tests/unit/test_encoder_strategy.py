from unittest.mock import MagicMock

from app.application.services.encoder_strategy import EncoderStrategy
from app.domain.enums.encoder_mode import EncoderMode
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.keep_interval import KeepInterval
from app.domain.models.processing_settings import ProcessingSettings
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService


def _settings() -> ProcessingSettings:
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


def test_selects_stream_copy_for_full_duration_keep() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=40.0)]
    selection = strategy.select(keep, 40.0, _settings())
    assert selection.mode is EncoderMode.STREAM_COPY
    ffmpeg.has_operational_encoder.assert_not_called()


def test_selects_nvenc_when_operational() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.return_value = True
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=10.0), KeepInterval(start=12.0, end=40.0)]
    selection = strategy.select(keep, 40.0, _settings())
    assert selection.mode is EncoderMode.NVENC
    assert selection.video_encoder == "h264_nvenc"
    ffmpeg.has_operational_encoder.assert_called_once_with("h264_nvenc")


def test_falls_back_to_cpu_when_nvenc_missing() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.return_value = False
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=10.0)]
    selection = strategy.select(keep, 20.0, _settings())
    assert selection.mode is EncoderMode.CPU
    assert selection.video_encoder == "libx264"


def test_falls_back_to_cpu_when_nvenc_listed_but_not_operational() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_encoder.return_value = True
    ffmpeg.has_operational_encoder.return_value = False
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=10.0)]
    selection = strategy.select(keep, 20.0, _settings())
    assert selection.mode is EncoderMode.CPU
    assert selection.video_encoder == "libx264"


def test_selects_qsv_when_nvenc_is_not_operational() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_qsv"
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=10.0)]
    selection = strategy.select(keep, 20.0, _settings())
    assert selection.mode is EncoderMode.QSV
    assert selection.video_encoder == "h264_qsv"
    assert "-global_quality" in selection.video_args


def test_nvenc_keeps_priority_over_qsv() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.return_value = True
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=10.0)]
    selection = strategy.select(keep, 20.0, _settings())
    assert selection.mode is EncoderMode.NVENC


def test_selects_amf_when_only_amf_is_operational() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_amf"
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=10.0)]
    selection = strategy.select(keep, 20.0, _settings())
    assert selection.mode is EncoderMode.AMF
    assert selection.video_encoder == "h264_amf"
    assert "-rc" in selection.video_args
    assert "cqp" in selection.video_args
    assert "-qp_i" in selection.video_args


def test_qsv_priority_over_amf() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.side_effect = lambda name: name in {
        "h264_qsv",
        "h264_amf",
    }
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=10.0)]
    selection = strategy.select(keep, 20.0, _settings())
    assert selection.mode is EncoderMode.QSV


def test_fallback_selection_skips_failed_and_uses_amf() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_amf"
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)

    selection = strategy.fallback_selection(
        {"h264_nvenc", "h264_qsv"},
        PerformanceMode.BALANCED,
    )

    assert selection.mode is EncoderMode.AMF
    assert selection.video_encoder == "h264_amf"


def test_fallback_selection_returns_cpu_when_everything_failed() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.return_value = False
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)

    selection = strategy.fallback_selection(
        {"h264_nvenc", "h264_qsv", "h264_amf"},
        PerformanceMode.BALANCED,
    )

    assert selection.mode is EncoderMode.CPU
    assert selection.video_encoder == "libx264"


def test_selects_cpu_when_no_hardware_encoder_is_operational() -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.has_operational_encoder.return_value = False
    strategy = EncoderStrategy(ffmpeg_service=ffmpeg)
    keep = [KeepInterval(start=0.0, end=10.0)]
    selection = strategy.select(keep, 20.0, _settings())
    assert selection.mode is EncoderMode.CPU
    assert selection.video_encoder == "libx264"
