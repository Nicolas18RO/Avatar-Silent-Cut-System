from enum import StrEnum


class ProcessingStage(StrEnum):
    VALIDATING = "validating"
    ANALYZING = "analyzing"
    DETECTING = "detecting"
    PLANNING = "planning"
    ENCODING = "encoding"
    FINALIZING = "finalizing"
