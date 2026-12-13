from __future__ import annotations

from PySide6.QtWidgets import (
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.domain.models.processing_progress import ProcessingProgress
from app.presentation.formatters import format_duration
from app.presentation.stage_labels import encoder_display_name, ordered_stages, stage_label


class ProcessingPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._stage_labels: dict[str, QLabel] = {}
        stages_layout = QVBoxLayout()
        for stage in ordered_stages():
            label = QLabel(f"○ {stage_label(stage)}")
            self._stage_labels[stage] = label
            stages_layout.addWidget(label)

        self._encoder_label = QLabel("Motor: —")
        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._elapsed_label = QLabel("Tiempo transcurrido: 00:00")
        self._cancel_button = QPushButton("Cancelar")

        layout = QVBoxLayout(self)
        layout.addLayout(stages_layout)
        layout.addWidget(self._encoder_label)
        layout.addWidget(self._progress)
        layout.addWidget(self._elapsed_label)
        layout.addStretch()
        layout.addWidget(self._cancel_button)

    @property
    def cancel_button(self) -> QPushButton:
        return self._cancel_button

    def reset(self) -> None:
        self._progress.setValue(0)
        self._encoder_label.setText("Motor: —")
        self._elapsed_label.setText("Tiempo transcurrido: 00:00")
        for stage in ordered_stages():
            self._stage_labels[stage].setText(f"○ {stage_label(stage)}")

    def update_progress(self, progress: object) -> None:
        assert isinstance(progress, ProcessingProgress)
        stages = ordered_stages()
        try:
            current_index = stages.index(progress.stage)
        except ValueError:
            current_index = 0

        for index, stage in enumerate(stages):
            prefix = "✓" if index < current_index else "●" if index == current_index else "○"
            self._stage_labels[stage].setText(f"{prefix} {stage_label(stage)}")

        self._progress.setValue(int(progress.percent))
        self._elapsed_label.setText(f"Tiempo transcurrido: {format_duration(progress.elapsed)}")
        if progress.encoder:
            self._encoder_label.setText(f"Motor: {encoder_display_name(progress.encoder)}")
