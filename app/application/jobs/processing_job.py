from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from app.application.use_cases.process_video import ProcessVideoUseCase
from app.domain.models.processing_progress import ProcessingProgress
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.rules.errors import CancellationError, ProcessingError, SilentCutError
from app.infrastructure.ffmpeg.cancellation import CancellationToken


class ProcessingJob(QThread):
    progress = Signal(object)
    completed = Signal(object)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(
        self,
        input_path: str | Path,
        settings: ProcessingSettings,
        *,
        use_case: ProcessVideoUseCase | None = None,
    ) -> None:
        super().__init__()
        self._input_path = Path(input_path)
        self._settings = settings
        self._use_case = use_case or ProcessVideoUseCase()
        self._cancel_token = CancellationToken()
        self._last_error: SilentCutError | None = None

    @property
    def cancel_token(self) -> CancellationToken:
        return self._cancel_token

    @property
    def last_error(self) -> SilentCutError | None:
        return self._last_error

    def request_cancel(self) -> None:
        self._cancel_token.cancel()

    def run(self) -> None:
        try:
            result = self._use_case.execute(
                self._input_path,
                self._settings,
                progress_callback=self._emit_progress,
                cancel_token=self._cancel_token,
            )
            if self._cancel_token.is_cancelled():
                self.cancelled.emit()
            else:
                self.completed.emit(result)
        except CancellationError:
            self.cancelled.emit()
        except SilentCutError as exc:
            self._last_error = exc
            self.failed.emit(str(exc))
        except Exception as exc:  # noqa: BLE001 — surface unexpected worker failures to UI
            self._last_error = ProcessingError(str(exc))
            self.failed.emit(str(exc))

    def _emit_progress(self, progress: ProcessingProgress) -> None:
        self.progress.emit(progress)
