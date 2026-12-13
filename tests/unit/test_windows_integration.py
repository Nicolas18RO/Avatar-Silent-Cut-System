from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtCore import QCoreApplication

from app.infrastructure.windows.sleep_preventer import SleepPreventer


@pytest.fixture(scope="module")
def qt_app() -> QCoreApplication:
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


def test_acquire_and_release_are_idempotent() -> None:
    preventer = SleepPreventer()
    with patch("app.infrastructure.windows.sleep_preventer.sys.platform", "win32"), patch(
        "ctypes.windll"
    ) as windll:
        kernel32 = windll.kernel32
        preventer.acquire()
        preventer.acquire()
        preventer.release()
        preventer.release()
        assert kernel32.SetThreadExecutionState.call_count == 2


def test_noop_on_non_windows() -> None:
    preventer = SleepPreventer()
    with patch("app.infrastructure.windows.sleep_preventer.sys.platform", "linux"):
        preventer.acquire()
        assert preventer.is_active is False
        preventer.release()


def test_main_controller_acquires_sleep_when_enabled(qt_app: QCoreApplication, tmp_path) -> None:
    from app.application.controllers.main_controller import MainController
    from app.application.services.config_service import ConfigService
    from app.domain.models.media_info import MediaInfo

    sleep = MagicMock(spec=SleepPreventer)
    service = ConfigService(user_config_path=tmp_path / "config.json")
    controller = MainController(
        config_service=service,
        ffmpeg_service=MagicMock(),
        sleep_preventer=sleep,
    )
    controller._media = MediaInfo(
        path="C:/v.mp4",
        duration=1.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )
    controller._input_path = tmp_path / "v.mp4"

    with patch("app.application.controllers.main_controller.ProcessingJob") as job_cls:
        job = MagicMock()
        job_cls.return_value = job
        controller.start_processing()

    sleep.acquire.assert_called_once()
    job.start.assert_called_once()


def test_main_controller_skips_sleep_when_disabled(qt_app: QCoreApplication, tmp_path) -> None:
    from app.application.controllers.main_controller import MainController
    from app.application.services.config_service import AppConfig, ConfigService
    from app.domain.enums.performance_mode import PerformanceMode
    from app.domain.enums.silence_preset import SilencePreset
    from app.domain.models.media_info import MediaInfo

    sleep = MagicMock(spec=SleepPreventer)
    service = ConfigService(user_config_path=tmp_path / "config.json")
    controller = MainController(
        config_service=service,
        ffmpeg_service=MagicMock(),
        sleep_preventer=sleep,
    )
    controller._config = AppConfig(
        silence_preset=SilencePreset.RECOMMENDED,
        performance_mode=PerformanceMode.BALANCED,
        silence_threshold_db=-30.0,
        minimum_silence_duration=0.5,
        pre_margin=0.1,
        post_margin=0.1,
        output_directory=None,
        prevent_sleep=False,
    )
    controller._media = MediaInfo(
        path="C:/v.mp4",
        duration=1.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )
    controller._input_path = tmp_path / "v.mp4"

    with patch("app.application.controllers.main_controller.ProcessingJob") as job_cls:
        job_cls.return_value = MagicMock()
        controller.start_processing()

    sleep.acquire.assert_not_called()
