from pathlib import Path
from unittest.mock import MagicMock, patch

from app.main import main


def test_main_launches_gui(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))
    mock_app = MagicMock()
    mock_app.exec.return_value = 0

    with (
        patch("PySide6.QtWidgets.QApplication", return_value=mock_app),
        patch("PySide6.QtWidgets.QMessageBox"),
        patch("app.application.controllers.main_controller.MainController") as controller_cls,
        patch("app.presentation.windows.main_window.MainWindow") as window_cls,
        patch("app.main._check_media_engine", return_value=None),
        patch(
            "app.infrastructure.filesystem.job_workspace.cleanup_abandoned_workspaces",
        ) as cleanup,
    ):
        code = main()

    assert code == 0
    cleanup.assert_called_once()
    controller_cls.assert_called_once()
    window_cls.assert_called_once()
    window_cls.return_value.show.assert_called_once()
    mock_app.exec.assert_called_once()
