from __future__ import annotations

import sys
from collections.abc import Callable
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QByteArray
from PySide6.QtWidgets import QMessageBox, QWidget

_WM_QUERYENDSESSION = 0x0011


class WindowsShutdownFilter(QAbstractNativeEventFilter):
    """Intercept Windows shutdown/restart while processing is active."""

    def __init__(self, is_processing: Callable[[], bool]) -> None:
        super().__init__()
        self._is_processing = is_processing

    def nativeEventFilter(
        self,
        event_type: QByteArray | bytes | bytearray | memoryview,
        message: int,
    ) -> tuple[bool, int]:
        if sys.platform != "win32":
            return False, 0

        if isinstance(event_type, QByteArray):
            event_name = bytes(event_type.data()).decode("ascii", errors="ignore")
        elif isinstance(event_type, memoryview):
            event_name = event_type.tobytes().decode("ascii", errors="ignore")
        else:
            event_name = bytes(event_type).decode("ascii", errors="ignore")
        if event_name != "windows_generic_MSG":
            return False, 0

        msg = wintypes.MSG.from_address(int(message))
        if msg.message != _WM_QUERYENDSESSION:
            return False, 0

        if not self._is_processing():
            return False, 0

        reply = QMessageBox.question(
            None,
            "Procesamiento activo",
            (
                "SilentCut está procesando un video.\n\n"
                "¿Permitir que Windows se apague o reinicie?\n"
                "Elige «No» para cancelar el apagado y conservar el procesamiento."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.No:
            return True, 0
        return False, 0


def confirm_close_while_processing(parent: QWidget | None) -> bool:
    """Return True if the window may close while processing."""
    reply = QMessageBox.question(
        parent,
        "Procesamiento activo",
        (
            "Hay un video en procesamiento.\n\n"
            "¿Cerrar SilentCut de todos modos?\n"
            "El procesamiento se cancelará."
        ),
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return reply == QMessageBox.StandardButton.Yes
