from __future__ import annotations

import time
from collections.abc import Callable

from app.domain.enums.processing_stage import ProcessingStage
from app.domain.models.processing_progress import ProcessingProgress
from app.infrastructure.ffmpeg.cancellation import CancellationToken

ProgressCallback = Callable[[ProcessingProgress], None]

_STAGE_PERCENT: dict[ProcessingStage, float] = {
    ProcessingStage.VALIDATING: 5.0,
    ProcessingStage.ANALYZING: 10.0,
    ProcessingStage.DETECTING: 25.0,
    ProcessingStage.PLANNING: 30.0,
    ProcessingStage.ENCODING: 35.0,
    ProcessingStage.FINALIZING: 95.0,
}


class ProgressReporter:
    def __init__(
        self,
        callback: ProgressCallback | None,
        cancel_token: CancellationToken | None,
        *,
        started: float | None = None,
    ) -> None:
        self._callback = callback
        self._cancel_token = cancel_token
        self._started = started if started is not None else time.monotonic()  # must be monotonic()

    def checkpoint(self, stage: ProcessingStage, *, encoder: str | None = None) -> None:
        self.check_cancelled()
        if self._callback is None:
            return
        self._callback(
            ProcessingProgress(
                stage=stage.value,
                percent=_STAGE_PERCENT[stage],
                elapsed=time.monotonic() - self._started,
                encoder=encoder,
            )
        )

    def report_encoding(self, progress: ProcessingProgress) -> None:
        self.check_cancelled()
        if self._callback is None:
            return
        mapped_percent = 35.0 + (progress.percent * 0.6)
        self._callback(
            ProcessingProgress(
                stage=ProcessingStage.ENCODING.value,
                percent=min(95.0, mapped_percent),
                elapsed=progress.elapsed,
                speed=progress.speed,
                encoder=progress.encoder,
            )
        )

    def complete(self) -> None:
        if self._callback is None:
            return
        self._callback(
            ProcessingProgress(
                stage=ProcessingStage.FINALIZING.value,
                percent=100.0,
                elapsed=time.monotonic() - self._started,
            )
        )

    def check_cancelled(self) -> None:
        from app.domain.rules.errors import CancellationError

        if self._cancel_token and self._cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled")
