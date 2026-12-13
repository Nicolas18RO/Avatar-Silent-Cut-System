from __future__ import annotations

from app.domain.enums.encoder_mode import EncoderMode
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.models.encoder_selection import EncoderSelection

# Provisional values — finalize via scripts/benchmark.py (Tech Design §38).
_NVENC_PRESETS: dict[PerformanceMode, str] = {
    PerformanceMode.MAXIMUM: "p1",
    PerformanceMode.BALANCED: "p4",
}

_CPU_PRESETS: dict[PerformanceMode, str] = {
    PerformanceMode.MAXIMUM: "veryfast",
    PerformanceMode.BALANCED: "medium",
}

# QSV supports the same preset names used by the CPU path. Quality uses
# global_quality (ICQ), the QSV equivalent of CQ/CRF.
_QSV_PRESETS: dict[PerformanceMode, str] = {
    PerformanceMode.MAXIMUM: "veryfast",
    PerformanceMode.BALANCED: "medium",
}

# AMF exposes its own quality presets (speed/balanced/quality). Quality uses
# constant QP because it is the closest equivalent to CQ/CRF in this FFmpeg build.
_AMF_PRESETS: dict[PerformanceMode, str] = {
    PerformanceMode.MAXIMUM: "speed",
    PerformanceMode.BALANCED: "balanced",
}

_PROVISIONAL_CQ = 23
_PROVISIONAL_CRF = 23
_PROVISIONAL_QSV_QUALITY = 23
_PROVISIONAL_AMF_QP = 23


def selection_for_stream_copy() -> EncoderSelection:
    return EncoderSelection(
        mode=EncoderMode.STREAM_COPY,
        video_encoder="copy",
        video_args=(),
        audio_encoder="copy",
        audio_args=(),
    )


def selection_for_nvenc(performance_mode: PerformanceMode) -> EncoderSelection:
    preset = _NVENC_PRESETS[performance_mode]
    return EncoderSelection(
        mode=EncoderMode.NVENC,
        video_encoder="h264_nvenc",
        video_args=("-preset", preset, "-cq", str(_PROVISIONAL_CQ)),
        audio_encoder="aac",
        audio_args=("-b:a", "192k"),
    )


def selection_for_qsv(performance_mode: PerformanceMode) -> EncoderSelection:
    preset = _QSV_PRESETS[performance_mode]
    return EncoderSelection(
        mode=EncoderMode.QSV,
        video_encoder="h264_qsv",
        video_args=(
            "-preset",
            preset,
            "-global_quality",
            str(_PROVISIONAL_QSV_QUALITY),
        ),
        audio_encoder="aac",
        audio_args=("-b:a", "192k"),
    )


def selection_for_amf(performance_mode: PerformanceMode) -> EncoderSelection:
    preset = _AMF_PRESETS[performance_mode]
    return EncoderSelection(
        mode=EncoderMode.AMF,
        video_encoder="h264_amf",
        video_args=(
            "-quality",
            preset,
            "-rc",
            "cqp",
            "-qp_i",
            str(_PROVISIONAL_AMF_QP),
            "-qp_p",
            str(_PROVISIONAL_AMF_QP),
            "-qp_b",
            str(_PROVISIONAL_AMF_QP),
        ),
        audio_encoder="aac",
        audio_args=("-b:a", "192k"),
    )


def selection_for_cpu(performance_mode: PerformanceMode) -> EncoderSelection:
    preset = _CPU_PRESETS[performance_mode]
    return EncoderSelection(
        mode=EncoderMode.CPU,
        video_encoder="libx264",
        video_args=("-preset", preset, "-crf", str(_PROVISIONAL_CRF)),
        audio_encoder="aac",
        audio_args=("-b:a", "192k"),
    )
