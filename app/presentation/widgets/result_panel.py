from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFormLayout, QGroupBox, QLabel, QPushButton, QVBoxLayout, QWidget

from app.domain.models.processing_result import ProcessingResult
from app.presentation.formatters import format_duration


class ResultPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._result: ProcessingResult | None = None

        self._title = QLabel("✓ Video completado")
        self._title.setStyleSheet("font-size: 16px; font-weight: bold;")

        self._file_label = QLabel("—")
        self._original_label = QLabel("—")
        self._final_label = QLabel("—")
        self._removed_label = QLabel("—")
        self._processing_label = QLabel("—")
        self._output_label = QLabel("—")

        stats = QGroupBox("Resumen")
        stats_layout = QFormLayout(stats)
        stats_layout.addRow("Archivo:", self._file_label)
        stats_layout.addRow("Duración original:", self._original_label)
        stats_layout.addRow("Duración final:", self._final_label)
        stats_layout.addRow("Tiempo eliminado:", self._removed_label)
        stats_layout.addRow("Procesamiento:", self._processing_label)
        stats_layout.addRow("Salida:", self._output_label)

        self._open_video_button = QPushButton("Abrir video")
        self._open_folder_button = QPushButton("Abrir carpeta")
        self._new_video_button = QPushButton("Procesar otro video")

        self._open_video_button.clicked.connect(self._open_video)
        self._open_folder_button.clicked.connect(self._open_folder)

        layout = QVBoxLayout(self)
        layout.addWidget(self._title)
        layout.addWidget(stats)
        layout.addWidget(self._open_video_button)
        layout.addWidget(self._open_folder_button)
        layout.addStretch()
        layout.addWidget(self._new_video_button)

    @property
    def new_video_button(self) -> QPushButton:
        return self._new_video_button

    def show_result(self, result: object) -> None:
        assert isinstance(result, ProcessingResult)
        self._result = result
        self._file_label.setText(Path(result.input_path).name)
        self._original_label.setText(format_duration(result.original_duration))
        self._final_label.setText(format_duration(result.final_duration))
        self._removed_label.setText(format_duration(result.removed_duration))
        self._processing_label.setText(format_duration(result.processing_time))
        self._output_label.setText(Path(result.output_path).name)

    def _open_video(self) -> None:
        if self._result is None:
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(self._result.output_path))

    def _open_folder(self) -> None:
        if self._result is None:
            return
        folder = str(Path(self._result.output_path).parent)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
