from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.application.controllers.main_controller import MainController
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.media_info import MediaInfo
from app.presentation.formatters import format_duration, format_resolution
from app.presentation.widgets.drop_zone import DropZone


class SetupPanel(QWidget):
    select_file_requested = Signal()
    process_requested = Signal()
    advanced_settings_requested = Signal()

    def __init__(self, controller: MainController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._controller = controller

        self._drop_zone = DropZone()
        self._drop_zone.file_dropped.connect(self._controller.select_input)

        self._select_button = QPushButton("Seleccionar MP4")
        self._select_button.clicked.connect(self.select_file_requested.emit)

        self._file_info = QGroupBox("Información del video")
        self._name_label = QLabel("—")
        self._duration_label = QLabel("—")
        self._resolution_label = QLabel("—")
        self._format_label = QLabel("—")
        info_layout = QFormLayout(self._file_info)
        info_layout.addRow("Nombre:", self._name_label)
        info_layout.addRow("Duración:", self._duration_label)
        info_layout.addRow("Resolución:", self._resolution_label)
        info_layout.addRow("Formato:", self._format_label)
        self._file_info.setVisible(False)

        self._preset_combo = QComboBox()
        for preset, label in (
            (SilencePreset.RECOMMENDED, "Recomendado"),
            (SilencePreset.AGGRESSIVE, "Agresivo"),
            (SilencePreset.CONSERVATIVE, "Conservador"),
            (SilencePreset.CUSTOM, "Personalizado"),
        ):
            self._preset_combo.addItem(label, preset)
        self._preset_combo.currentIndexChanged.connect(self._on_preset_changed)

        self._performance_combo = QComboBox()
        for mode, label in (
            (PerformanceMode.MAXIMUM, "Máximo rendimiento"),
            (PerformanceMode.BALANCED, "Uso equilibrado"),
        ):
            self._performance_combo.addItem(label, mode)
        self._performance_combo.currentIndexChanged.connect(self._on_performance_changed)

        self._encoder_label = QLabel(controller.available_encoder_description())

        self._output_edit = QLineEdit()
        self._output_edit.setPlaceholderText("Misma carpeta que el original")
        self._output_browse = QPushButton("Examinar…")
        self._output_browse.clicked.connect(self._browse_output)
        output_row = QHBoxLayout()
        output_row.addWidget(self._output_edit)
        output_row.addWidget(self._output_browse)

        self._advanced_button = QPushButton("Configuración avanzada…")
        self._advanced_button.clicked.connect(self.advanced_settings_requested.emit)

        self._process_button = QPushButton("Procesar video")
        self._process_button.setEnabled(False)
        self._process_button.clicked.connect(self.process_requested.emit)

        options = QGroupBox("Opciones")
        options_layout = QFormLayout(options)
        options_layout.addRow("Preset:", self._preset_combo)
        options_layout.addRow("Recursos:", self._performance_combo)
        options_layout.addRow("Encoder:", self._encoder_label)
        options_layout.addRow("Carpeta de salida:", output_row)

        layout = QVBoxLayout(self)
        layout.addWidget(self._drop_zone)
        layout.addWidget(self._select_button)
        layout.addWidget(self._file_info)
        layout.addWidget(options)
        layout.addWidget(self._advanced_button)
        layout.addStretch()
        layout.addWidget(self._process_button)

        controller.media_loaded.connect(self._show_media)
        controller.media_cleared.connect(self._clear_media)
        controller.config_changed.connect(self._apply_config)
        controller.encoder_status_changed.connect(self._encoder_label.setText)

    def _show_media(self, media: object) -> None:
        assert isinstance(media, MediaInfo)
        self._file_info.setVisible(True)
        self._name_label.setText(Path(media.path).name)
        self._duration_label.setText(format_duration(media.duration))
        self._resolution_label.setText(format_resolution(media.width, media.height))
        self._format_label.setText("MP4")
        self._process_button.setEnabled(True)

    def _clear_media(self) -> None:
        self._file_info.setVisible(False)
        self._name_label.setText("—")
        self._duration_label.setText("—")
        self._resolution_label.setText("—")
        self._format_label.setText("—")
        self._process_button.setEnabled(False)

    def _apply_config(self, config: object) -> None:
        from app.application.services.config_service import AppConfig

        assert isinstance(config, AppConfig)
        self._set_combo_data(self._preset_combo, config.silence_preset)
        self._set_combo_data(self._performance_combo, config.performance_mode)
        self._output_edit.setText(config.output_directory or "")

    def _on_preset_changed(self) -> None:
        preset = self._preset_combo.currentData()
        if isinstance(preset, SilencePreset):
            self._controller.set_preset(preset)

    def _on_performance_changed(self) -> None:
        mode = self._performance_combo.currentData()
        if isinstance(mode, PerformanceMode):
            self._controller.set_performance_mode(mode)

    def _browse_output(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, "Carpeta de salida")
        if directory:
            self._output_edit.setText(directory)
            self._controller.set_output_directory(directory)

    def sync_output_directory(self) -> None:
        text = self._output_edit.text().strip()
        self._controller.set_output_directory(text or None)

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: object) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.blockSignals(True)
            combo.setCurrentIndex(index)
            combo.blockSignals(False)
