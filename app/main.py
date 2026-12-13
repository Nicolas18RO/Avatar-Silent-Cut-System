"""SilentCut desktop entry point."""

from __future__ import annotations

import sys


def _check_media_engine() -> str | None:
    try:
        from app.infrastructure.ffmpeg.binary_paths import resolve_ffmpeg_path, resolve_ffprobe_path

        resolve_ffmpeg_path()
        resolve_ffprobe_path()
    except FileNotFoundError:
        return (
            "No se encontró FFmpeg o FFprobe.\n\n"
            "Instálalos en el sistema o colócalos en resources/ffmpeg/ y resources/ffprobe/."
        )
    return None


def main() -> int:
    import sys

    from PySide6.QtWidgets import QApplication, QMessageBox

    from app.application.controllers.main_controller import MainController
    from app.presentation.windows.main_window import MainWindow
    from app.presentation.windows.shutdown_handler import WindowsShutdownFilter

    app = QApplication(sys.argv)
    app.setApplicationName("SilentCut")
    app.setOrganizationName("SilentCut")

    missing = _check_media_engine()
    if missing is not None:
        QMessageBox.warning(None, "SilentCut — motor multimedia", missing)

    from app.infrastructure.filesystem.job_workspace import cleanup_abandoned_workspaces

    cleanup_abandoned_workspaces()

    controller = MainController()
    if sys.platform == "win32":
        app.installNativeEventFilter(WindowsShutdownFilter(lambda: controller.is_processing))

    window = MainWindow(controller)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
