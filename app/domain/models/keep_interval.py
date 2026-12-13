from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class KeepInterval:
    start: float
    end: float

    def __post_init__(self) -> None:
        if self.end < self.start:
            msg = "KeepInterval end must be >= start"
            raise ValueError(msg)

    @property
    def duration(self) -> float:
        return self.end - self.start
