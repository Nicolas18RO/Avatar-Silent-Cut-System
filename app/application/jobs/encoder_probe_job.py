from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from app.application.services.encoder_strategy import EncoderStrategy
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService


class EncoderProbeJob(QThread):
    """Detect the best usable hardware encoder off the GUI thread."""

    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, *, ffmpeg_service: FFmpegService | None = None) -> None:
        super().__init__()
        self._strategy = EncoderStrategy(ffmpeg_service)

    def run(self) -> None:
        try:
            self.completed.emit(self._strategy.detect_hardware_encoder())
        except Exception as exc:  # noqa: BLE001 — probe failures must not crash the GUI
            self.failed.emit(str(exc))
