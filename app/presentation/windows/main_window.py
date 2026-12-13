from __future__ import annotations

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app import __version__
from app.application.controllers.main_controller import MainController
from app.application.services.user_error_messages import user_error_body, user_error_title
from app.presentation.dialogs.advanced_settings_dialog import AdvancedSettingsDialog
from app.presentation.dialogs.error_dialog import ErrorDialog
from app.presentation.widgets.processing_panel import ProcessingPanel
from app.presentation.widgets.result_panel import ResultPanel
from app.presentation.widgets.setup_panel import SetupPanel
from app.presentation.windows.shutdown_handler import confirm_close_while_processing


class MainWindow(QMainWindow):
    def __init__(self, controller: MainController, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._controller = controller
        self.setWindowTitle(f"SilentCut v{__version__}")
        self.setMinimumSize(720, 620)

        self._stack = QStackedWidget()
        self._setup_panel = SetupPanel(controller)
        self._processing_panel = ProcessingPanel()
        self._result_panel = ResultPanel()
        self._stack.addWidget(self._setup_panel)
        self._stack.addWidget(self._processing_panel)
        self._stack.addWidget(self._result_panel)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.addWidget(self._stack)
        self.setCentralWidget(container)

        self._status_label = QLabel()
        status = QStatusBar()
        status.addWidget(self._status_label, 1)
        self.setStatusBar(status)

        self._setup_panel.select_file_requested.connect(self._select_file)
        self._setup_panel.process_requested.connect(self._start_processing)
        self._setup_panel.advanced_settings_requested.connect(self._open_advanced_settings)
        self._processing_panel.cancel_button.clicked.connect(controller.cancel_processing)
        self._result_panel.new_video_button.clicked.connect(controller.reset_for_new_video)

        controller.status_message.connect(self._status_label.setText)
        controller.view_changed.connect(self._switch_view)
        controller.progress_updated.connect(self._processing_panel.update_progress)
        controller.processing_completed.connect(self._result_panel.show_result)
        controller.processing_failed.connect(self._show_error)
        controller.processing_cancelled.connect(self._on_cancelled)
        controller.probe_failed.connect(self._show_probe_error)

        controller.startup()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._controller.is_processing:
            if not confirm_close_while_processing(self):
                event.ignore()
                return
            self._controller.cancel_processing()
        self._controller.shutdown()
        event.accept()

    def _select_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar video MP4",
            "",
            "Videos MP4 (*.mp4)",
        )
        if path:
            self._controller.select_input(path)

    def _start_processing(self) -> None:
        self._setup_panel.sync_output_directory()
        self._processing_panel.reset()
        self._controller.start_processing()

    def _open_advanced_settings(self) -> None:
        ffmpeg_version, ffprobe_version = self._controller.technical_versions()
        dialog = AdvancedSettingsDialog(
            self._controller.config,
            encoder_description=self._controller.available_encoder_description(),
            ffmpeg_version=ffmpeg_version,
            ffprobe_version=ffprobe_version,
            parent=self,
        )
        if dialog.exec() == AdvancedSettingsDialog.DialogCode.Accepted:
            self._controller.update_config(dialog.result_config())

    def _switch_view(self, view: str) -> None:
        mapping = {
            MainController.VIEW_SETUP: 0,
            MainController.VIEW_PROCESSING: 1,
            MainController.VIEW_RESULT: 2,
        }
        index = mapping.get(view, 0)
        self._stack.setCurrentIndex(index)

    def _show_error(self, title: str, message: str) -> None:
        dialog = ErrorDialog(title, message, show_retry=True, parent=self)
        if dialog.exec() == ErrorDialog.DialogCode.Accepted and dialog.retry_requested:
            self._controller.retry_processing()

    def _show_probe_error(self, message: str) -> None:
        QMessageBox.warning(
            self,
            user_error_title(),
            user_error_body(message),
        )

    def _on_cancelled(self) -> None:
        QMessageBox.information(self, "Procesamiento cancelado", "El procesamiento fue cancelado.")
