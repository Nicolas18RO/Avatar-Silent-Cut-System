from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.application.services.config_service import AppConfig
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.rules.presets import preset_detection_params


class AdvancedSettingsDialog(QDialog):
    def __init__(
        self,
        config: AppConfig,
        *,
        encoder_description: str,
        ffmpeg_version: str | None = None,
        ffprobe_version: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Configuración avanzada")
        self.setMinimumWidth(460)
        self._config = config

        self._performance_combo = QComboBox()
        for mode, label in (
            (PerformanceMode.MAXIMUM, "Máximo rendimiento"),
            (PerformanceMode.BALANCED, "Uso equilibrado"),
        ):
            self._performance_combo.addItem(label, mode)

        self._threshold = QDoubleSpinBox()
        self._threshold.setRange(-80.0, 0.0)
        self._threshold.setSingleStep(1.0)
        self._minimum = QDoubleSpinBox()
        self._minimum.setRange(0.05, 10.0)
        self._minimum.setSingleStep(0.05)
        self._pre_margin = QDoubleSpinBox()
        self._pre_margin.setRange(0.0, 5.0)
        self._pre_margin.setSingleStep(0.05)
        self._post_margin = QDoubleSpinBox()
        self._post_margin.setRange(0.0, 5.0)
        self._post_margin.setSingleStep(0.05)

        self._output_edit = QLineEdit()
        self._prevent_sleep = QCheckBox("Evitar suspensión durante el procesamiento")

        processing = QGroupBox("Procesamiento")
        processing_layout = QFormLayout(processing)
        processing_layout.addRow("Modo:", self._performance_combo)

        detection = QGroupBox("Detección")
        detection_layout = QFormLayout(detection)
        detection_layout.addRow("Umbral (dB):", self._threshold)
        detection_layout.addRow("Duración mínima (s):", self._minimum)
        detection_layout.addRow("Margen anterior (s):", self._pre_margin)
        detection_layout.addRow("Margen posterior (s):", self._post_margin)

        output = QGroupBox("Salida")
        output_layout = QFormLayout(output)
        output_layout.addRow("Carpeta:", self._output_edit)

        system = QGroupBox("Sistema")
        system_layout = QVBoxLayout(system)
        system_layout.addWidget(self._prevent_sleep)

        tech = QGroupBox("Información técnica")
        tech_layout = QFormLayout(tech)
        tech_layout.addRow("FFmpeg:", QLabel(ffmpeg_version or "No disponible"))
        tech_layout.addRow("FFprobe:", QLabel(ffprobe_version or "No disponible"))
        tech_layout.addRow("Encoder:", QLabel(encoder_description))

        restore_button = QPushButton("Restaurar recomendados")
        restore_button.clicked.connect(self._restore_defaults)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(processing)
        layout.addWidget(detection)
        layout.addWidget(output)
        layout.addWidget(system)
        layout.addWidget(tech)
        layout.addWidget(restore_button)
        layout.addWidget(buttons)

        self._load_config(config)
        self._wire_detection_edits()

    def result_config(self) -> AppConfig:
        mode = self._performance_combo.currentData()
        if not isinstance(mode, PerformanceMode):
            mode = PerformanceMode.BALANCED
        return AppConfig(
            silence_preset=SilencePreset.CUSTOM,
            performance_mode=mode,
            silence_threshold_db=self._threshold.value(),
            minimum_silence_duration=self._minimum.value(),
            pre_margin=self._pre_margin.value(),
            post_margin=self._post_margin.value(),
            output_directory=self._output_edit.text().strip() or None,
            prevent_sleep=self._prevent_sleep.isChecked(),
        )

    def _load_config(self, config: AppConfig) -> None:
        index = self._performance_combo.findData(config.performance_mode)
        if index >= 0:
            self._performance_combo.setCurrentIndex(index)

        params = preset_detection_params(config.silence_preset)
        if params is not None:
            self._threshold.setValue(params.silence_threshold_db)
            self._minimum.setValue(params.minimum_silence_duration)
            self._pre_margin.setValue(params.pre_margin)
            self._post_margin.setValue(params.post_margin)
        else:
            self._threshold.setValue(config.silence_threshold_db)
            self._minimum.setValue(config.minimum_silence_duration)
            self._pre_margin.setValue(config.pre_margin)
            self._post_margin.setValue(config.post_margin)

        self._output_edit.setText(config.output_directory or "")
        self._prevent_sleep.setChecked(config.prevent_sleep)

    def _wire_detection_edits(self) -> None:
        for widget in (self._threshold, self._minimum, self._pre_margin, self._post_margin):
            widget.valueChanged.connect(lambda *_: None)

    def _restore_defaults(self) -> None:
        from app.application.services.config_service import ConfigService

        defaults = ConfigService().load_defaults()
        self._load_config(defaults)
