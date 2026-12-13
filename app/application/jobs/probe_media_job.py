from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from app.application.services.media_validator import MediaValidator
from app.domain.rules.errors import SilentCutError


class ProbeMediaJob(QThread):
    completed = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        input_path: str | Path,
        *,
        validator: MediaValidator | None = None,
    ) -> None:
        super().__init__()
        self._input_path = Path(input_path)
        self._validator = validator or MediaValidator()

    def run(self) -> None:
        try:
            media = self._validator.validate_and_probe(self._input_path)
            self.completed.emit(media)
        except SilentCutError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # noqa: BLE001 — surface probe failures to UI
            self.failed.emit(str(exc))
