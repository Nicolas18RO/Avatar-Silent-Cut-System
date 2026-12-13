"""Domain rules and error types."""

from app.domain.rules.errors import (
    CancellationError,
    ProcessingError,
    SilentCutError,
    StateTransitionError,
    ValidationError,
)
from app.domain.rules.presets import (
    DetectionParams,
    preset_detection_params,
    resolve_detection_settings,
)
from app.domain.rules.state_transitions import can_transition, validate_transition

__all__ = [
    "DetectionParams",
    "CancellationError",
    "ProcessingError",
    "SilentCutError",
    "StateTransitionError",
    "ValidationError",
    "can_transition",
    "preset_detection_params",
    "resolve_detection_settings",
    "validate_transition",
]
