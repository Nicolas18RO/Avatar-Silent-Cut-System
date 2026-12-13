from __future__ import annotations

from app.domain.enums.encoder_mode import EncoderMode
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.models.encoder_selection import EncoderSelection
from app.domain.models.keep_interval import KeepInterval
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.rules.encoding_params import (
    selection_for_amf,
    selection_for_cpu,
    selection_for_nvenc,
    selection_for_qsv,
    selection_for_stream_copy,
)
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService

_FULL_COVERAGE_TOLERANCE = 0.05


class EncoderStrategy:
    """Select encoding path: stream copy, hardware encoders, or CPU fallback."""

    NVENC_ENCODER = "h264_nvenc"
    QSV_ENCODER = "h264_qsv"
    AMF_ENCODER = "h264_amf"

    HARDWARE_ENCODERS: tuple[str, ...] = (
        NVENC_ENCODER,
        QSV_ENCODER,
        AMF_ENCODER,
    )

    def __init__(self, ffmpeg_service: FFmpegService | None = None) -> None:
        self._ffmpeg = ffmpeg_service or FFmpegService()

    def detect_hardware_encoder(self) -> str | None:
        """Return the first operational hardware encoder, or None.

        Probes are cached by FFmpeg path, so this costs nothing after the first
        call. NVENC keeps priority to preserve existing NVIDIA behaviour.
        """
        for encoder in self.HARDWARE_ENCODERS:
            if self._ffmpeg.has_operational_encoder(encoder):
                return encoder
        return None

    def select(
        self,
        keep_intervals: list[KeepInterval],
        duration: float,
        settings: ProcessingSettings,
    ) -> EncoderSelection:
        if self._can_stream_copy_full_file(keep_intervals, duration):
            return selection_for_stream_copy()

        hardware_encoder = self.detect_hardware_encoder()
        if hardware_encoder is not None:
            return self.selection_for_encoder(
                hardware_encoder,
                settings.performance_mode,
            )

        return selection_for_cpu(settings.performance_mode)

    def fallback_selection(
        self,
        failed_encoders: set[str],
        performance_mode: PerformanceMode,
    ) -> EncoderSelection:
        """Next operational hardware encoder, or CPU. Never retries a failed one."""
        for encoder in self.HARDWARE_ENCODERS:
            if encoder in failed_encoders:
                continue
            if self._ffmpeg.has_operational_encoder(encoder):
                return self.selection_for_encoder(encoder, performance_mode)
        return selection_for_cpu(performance_mode)

    @staticmethod
    def selection_for_encoder(
        encoder: str,
        performance_mode: PerformanceMode,
    ) -> EncoderSelection:
        if encoder == EncoderStrategy.NVENC_ENCODER:
            return selection_for_nvenc(performance_mode)
        if encoder == EncoderStrategy.QSV_ENCODER:
            return selection_for_qsv(performance_mode)
        if encoder == EncoderStrategy.AMF_ENCODER:
            return selection_for_amf(performance_mode)
        return selection_for_cpu(performance_mode)

    @staticmethod
    def _can_stream_copy_full_file(
        keep_intervals: list[KeepInterval],
        duration: float,
    ) -> bool:
        if len(keep_intervals) != 1:
            return False
        interval = keep_intervals[0]
        starts_at_beginning = interval.start <= _FULL_COVERAGE_TOLERANCE
        ends_at_finish = interval.end >= duration - _FULL_COVERAGE_TOLERANCE
        return starts_at_beginning and ends_at_finish

    @staticmethod
    def can_stream_copy_full_file(
        keep_intervals: list[KeepInterval],
        duration: float,
    ) -> bool:
        return EncoderStrategy._can_stream_copy_full_file(keep_intervals, duration)

    @staticmethod
    def encoder_label(selection: EncoderSelection) -> str:
        if selection.mode is EncoderMode.STREAM_COPY:
            return "stream_copy"
        return selection.video_encoder
