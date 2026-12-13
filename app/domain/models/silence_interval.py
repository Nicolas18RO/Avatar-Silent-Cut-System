from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SilenceInterval:
    start: float
    end: float
    duration: float

    def __post_init__(self) -> None:
        if self.end < self.start:
            msg = "SilenceInterval end must be >= start"
            raise ValueError(msg)
        if self.duration < 0:
            msg = "SilenceInterval duration must be non-negative"
            raise ValueError(msg)
