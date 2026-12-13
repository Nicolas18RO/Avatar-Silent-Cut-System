class SilentCutError(Exception):
    """Base exception for SilentCut domain and application errors."""


class ValidationError(SilentCutError):
    """Raised when input validation fails."""


class ProcessingError(SilentCutError):
    """Raised when media processing fails.

    Optional attributes carry diagnostic context for logs. They must never
    change control flow.
    """

    def __init__(
        self,
        message: str,
        *,
        stage: str | None = None,
        selected_encoder: str | None = None,
        failed_encoder: str | None = None,
        final_encoder: str | None = None,
        fallback_used: bool = False,
        fallback_reason: str | None = None,
        exit_code: int | None = None,
        command: str | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.selected_encoder = selected_encoder
        self.failed_encoder = failed_encoder
        self.final_encoder = final_encoder
        self.fallback_used = fallback_used
        self.fallback_reason = fallback_reason
        self.exit_code = exit_code
        self.command = command


class StateTransitionError(SilentCutError):
    """Raised when an invalid processing state transition is attempted."""


class CancellationError(SilentCutError):
    """Raised when processing is cancelled by the user."""
