from dataclasses import dataclass

from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset


@dataclass(frozen=True, slots=True)
class ProcessingSettings:
    silence_threshold_db: float
    minimum_silence_duration: float
    pre_margin: float
    post_margin: float
    preset: SilencePreset
    performance_mode: PerformanceMode
    output_directory: str | None
    prevent_sleep: bool
