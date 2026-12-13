from enum import StrEnum


class SilencePreset(StrEnum):
    RECOMMENDED = "recommended"
    AGGRESSIVE = "aggressive"
    CONSERVATIVE = "conservative"
    CUSTOM = "custom"
