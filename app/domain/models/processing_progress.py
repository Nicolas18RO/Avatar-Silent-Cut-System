from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProcessingProgress:
    stage: str
    percent: float
    elapsed: float
    speed: float | None = None
    encoder: str | None = None

    def __post_init__(self) -> None:
        if self.percent < 0 or self.percent > 100:
            msg = "percent must be between 0 and 100"
            raise ValueError(msg)
        if self.elapsed < 0:
            msg = "elapsed must be non-negative"
            raise ValueError(msg)
