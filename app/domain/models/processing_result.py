from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProcessingResult:
    input_path: str
    output_path: str
    original_duration: float
    final_duration: float
    removed_duration: float
    processing_time: float
    encoder: str
    encoder_fallback_reason: str | None = None
    failed_encoder: str | None = None

    def __post_init__(self) -> None:
        if self.original_duration < 0 or self.final_duration < 0:
            msg = "Durations must be non-negative"
            raise ValueError(msg)
        if self.removed_duration < 0:
            msg = "removed_duration must be non-negative"
            raise ValueError(msg)
        if self.processing_time < 0:
            msg = "processing_time must be non-negative"
            raise ValueError(msg)
