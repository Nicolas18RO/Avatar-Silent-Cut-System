import pytest

from app.domain.enums.processing_state import ProcessingState
from app.domain.rules.errors import StateTransitionError
from app.domain.rules.state_transitions import can_transition, validate_transition


@pytest.mark.parametrize(
    ("current", "next_state", "expected"),
    [
        (ProcessingState.IDLE, ProcessingState.VALIDATING, True),
        (ProcessingState.VALIDATING, ProcessingState.ANALYZING, True),
        (ProcessingState.PROCESSING, ProcessingState.FINALIZING, True),
        (ProcessingState.PROCESSING, ProcessingState.COMPLETED, False),
        (ProcessingState.FINALIZING, ProcessingState.COMPLETED, True),
        (ProcessingState.COMPLETED, ProcessingState.IDLE, True),
        (ProcessingState.ERROR, ProcessingState.IDLE, True),
        (ProcessingState.CANCELLED, ProcessingState.PROCESSING, False),
    ],
)
def test_can_transition(
    current: ProcessingState,
    next_state: ProcessingState,
    expected: bool,
) -> None:
    assert can_transition(current, next_state) is expected


def test_validate_transition_raises_on_invalid_move() -> None:
    with pytest.raises(StateTransitionError, match="Invalid state transition"):
        validate_transition(ProcessingState.IDLE, ProcessingState.COMPLETED)


def test_processing_can_finish_or_cancel() -> None:
    assert can_transition(ProcessingState.PROCESSING, ProcessingState.CANCELLED) is True
    assert can_transition(ProcessingState.PROCESSING, ProcessingState.ERROR) is True
