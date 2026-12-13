from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.processing_settings import ProcessingSettings


@dataclass(frozen=True, slots=True)
class DetectionParams:
    """Provisional detection parameters until benchmark (Phase 6)."""

    silence_threshold_db: float
    minimum_silence_duration: float
    pre_margin: float
    post_margin: float


# Values are provisional placeholders — finalize via scripts/benchmark.py (Tech Design §38).
_PRESET_VALUES: dict[SilencePreset, DetectionParams] = {
    SilencePreset.RECOMMENDED: DetectionParams(
        silence_threshold_db=-30.0,
        minimum_silence_duration=0.5,
        pre_margin=0.1,
        post_margin=0.1,
    ),
    SilencePreset.AGGRESSIVE: DetectionParams(
        silence_threshold_db=-35.0,
        minimum_silence_duration=0.3,
        pre_margin=0.05,
        post_margin=0.05,
    ),
    SilencePreset.CONSERVATIVE: DetectionParams(
        silence_threshold_db=-25.0,
        minimum_silence_duration=0.8,
        pre_margin=0.15,
        post_margin=0.15,
    ),
}


def preset_detection_params(preset: SilencePreset) -> DetectionParams | None:
    if preset is SilencePreset.CUSTOM:
        return None
    return _PRESET_VALUES[preset]


def resolve_detection_settings(settings: ProcessingSettings) -> ProcessingSettings:
    """Apply preset overrides; CUSTOM keeps manual values from settings."""
    preset_params = preset_detection_params(settings.preset)
    if preset_params is None:
        return settings

    return ProcessingSettings(
        silence_threshold_db=preset_params.silence_threshold_db,
        minimum_silence_duration=preset_params.minimum_silence_duration,
        pre_margin=preset_params.pre_margin,
        post_margin=preset_params.post_margin,
        preset=settings.preset,
        performance_mode=settings.performance_mode,
        output_directory=settings.output_directory,
        prevent_sleep=settings.prevent_sleep,
    )
