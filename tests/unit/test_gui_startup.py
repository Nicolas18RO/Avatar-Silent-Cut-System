"""GUI startup checks run in a subprocess to isolate Qt from other tests."""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

_SCRIPT = textwrap.dedent(
    '''
    import sys
    from pathlib import Path
    from unittest.mock import MagicMock

    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QApplication

    from app.application.controllers.main_controller import MainController
    from app.application.services.config_service import ConfigService
    from app.infrastructure.logging.error_logger import ErrorLogger
    from app.presentation.windows.main_window import MainWindow

    work_dir = Path(sys.argv[1])
    mode = sys.argv[2]

    app = QApplication([])
    ffmpeg = MagicMock()
    if mode == "timeout":
        ffmpeg.has_operational_encoder.side_effect = TimeoutError("probe timed out")
    else:
        ffmpeg.has_operational_encoder.return_value = False

    controller = MainController(
        config_service=ConfigService(user_config_path=work_dir / "config.json"),
        ffmpeg_service=ffmpeg,
        error_logger=ErrorLogger(work_dir / "logs"),
    )
    window = MainWindow(controller)

    loop = QEventLoop()
    timer = QTimer()
    timer.setInterval(25)

    def ready() -> bool:
        text = controller.available_encoder_description()
        return text == "CPU (libx264)" if mode == "no_nvidia" else "no se pudo comprobar" in text


    timer.timeout.connect(lambda: loop.quit() if ready() else None)
    timer.start()
    QTimer.singleShot(3000, loop.quit)
    loop.exec()
    timer.stop()

    assert ready(), controller.available_encoder_description()
    label = window._setup_panel._encoder_label.text()
    if mode == "no_nvidia":
        assert label == "CPU (libx264)", label
    else:
        assert "no se pudo comprobar la aceleración por hardware" in label, label

    window.close()
    print("OK")
    '''
)


def _run_startup(mode: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    return subprocess.run(
        [sys.executable, "-c", _SCRIPT, str(tmp_path), mode],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def test_window_starts_without_nvidia(tmp_path: Path) -> None:
    result = _run_startup("no_nvidia", tmp_path)
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout


def test_window_survives_encoder_probe_failure(tmp_path: Path) -> None:
    result = _run_startup("timeout", tmp_path)
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout
