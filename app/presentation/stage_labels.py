from __future__ import annotations

from app.domain.enums.processing_stage import ProcessingStage

_STAGE_LABELS: dict[str, str] = {
    ProcessingStage.VALIDATING.value: "Validando archivo",
    ProcessingStage.ANALYZING.value: "Analizando archivo",
    ProcessingStage.DETECTING.value: "Detectando silencios",
    ProcessingStage.PLANNING.value: "Planificando segmentos",
    ProcessingStage.ENCODING.value: "Generando video",
    ProcessingStage.FINALIZING.value: "Finalizando archivo",
}

_ORDERED_STAGES: tuple[str, ...] = tuple(stage.value for stage in ProcessingStage)


def stage_label(stage: str) -> str:
    return _STAGE_LABELS.get(stage, stage)


def ordered_stages() -> tuple[str, ...]:
    return _ORDERED_STAGES


def encoder_display_name(encoder: str | None) -> str:
    if encoder is None:
        return "—"
    if encoder == "h264_nvenc":
        return "NVIDIA NVENC"
    if encoder == "h264_qsv":
        return "Intel Quick Sync"
    if encoder == "h264_amf":
        return "AMD AMF"
    if encoder == "stream_copy":
        return "Copia directa"
    if encoder == "libx264":
        return "CPU (libx264)"
    return encoder
