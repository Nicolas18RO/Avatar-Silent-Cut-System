from enum import StrEnum


class ProcessingState(StrEnum):
    IDLE = "idle"
    VALIDATING = "validating"
    ANALYZING = "analyzing"
    DETECTING = "detecting"
    PLANNING = "planning"
    PROCESSING = "processing"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"
