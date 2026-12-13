from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPushButton, QVBoxLayout, QWidget


class ErrorDialog(QDialog):
    def __init__(
        self,
        title: str,
        message: str,
        *,
        show_retry: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self._retry_requested = False

        body = QLabel(message)
        body.setWordWrap(True)

        buttons = QDialogButtonBox()
        if show_retry:
            retry = QPushButton("Reintentar")
            retry.clicked.connect(self._retry)
            buttons.addButton(retry, QDialogButtonBox.ButtonRole.ActionRole)
        close = QPushButton("Cerrar")
        close.clicked.connect(self.reject)
        buttons.addButton(close, QDialogButtonBox.ButtonRole.RejectRole)

        layout = QVBoxLayout(self)
        layout.addWidget(body)
        layout.addWidget(buttons)

    @property
    def retry_requested(self) -> bool:
        return self._retry_requested

    def _retry(self) -> None:
        self._retry_requested = True
        self.accept()
