from app.domain.enums.processing_state import ProcessingState
from app.domain.rules.errors import StateTransitionError

_TERMINAL_STATES = frozenset(
    {
        ProcessingState.COMPLETED,
        ProcessingState.CANCELLED,
        ProcessingState.ERROR,
    }
)

_VALID_TRANSITIONS: dict[ProcessingState, frozenset[ProcessingState]] = {
    ProcessingState.IDLE: frozenset(
        {
            ProcessingState.VALIDATING,
            ProcessingState.ERROR,
        }
    ),
    ProcessingState.VALIDATING: frozenset(
        {
            ProcessingState.ANALYZING,
            ProcessingState.ERROR,
            ProcessingState.IDLE,
        }
    ),
    ProcessingState.ANALYZING: frozenset(
        {
            ProcessingState.DETECTING,
            ProcessingState.ERROR,
            ProcessingState.CANCELLED,
        }
    ),
    ProcessingState.DETECTING: frozenset(
        {
            ProcessingState.PLANNING,
            ProcessingState.ERROR,
            ProcessingState.CANCELLED,
        }
    ),
    ProcessingState.PLANNING: frozenset(
        {
            ProcessingState.PROCESSING,
            ProcessingState.ERROR,
            ProcessingState.CANCELLED,
        }
    ),
    ProcessingState.PROCESSING: frozenset(
        {
            ProcessingState.FINALIZING,
            ProcessingState.ERROR,
            ProcessingState.CANCELLED,
        }
    ),
    ProcessingState.FINALIZING: frozenset(
        {
            ProcessingState.COMPLETED,
            ProcessingState.ERROR,
            ProcessingState.CANCELLED,
        }
    ),
    ProcessingState.COMPLETED: frozenset({ProcessingState.IDLE}),
    ProcessingState.CANCELLED: frozenset({ProcessingState.IDLE}),
    ProcessingState.ERROR: frozenset({ProcessingState.IDLE}),
}


def can_transition(current: ProcessingState, next_state: ProcessingState) -> bool:
    if current in _TERMINAL_STATES and next_state != ProcessingState.IDLE:
        return next_state == current
    allowed = _VALID_TRANSITIONS.get(current, frozenset())
    return next_state in allowed


def validate_transition(current: ProcessingState, next_state: ProcessingState) -> None:
    if not can_transition(current, next_state):
        msg = f"Invalid state transition: {current.value} -> {next_state.value}"
        raise StateTransitionError(msg)
