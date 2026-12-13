from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtCore import QCoreApplication

from app.application.controllers.main_controller import MainController
from app.application.services.config_service import ConfigService
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.media_info import MediaInfo


@pytest.fixture(scope="module")
def qt_app() -> QCoreApplication:
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


@patch("app.application.controllers.main_controller.EncoderProbeJob")
def test_startup_emits_config(
    probe_job_cls: MagicMock,
    qt_app: QCoreApplication,
    tmp_path: Path,
) -> None:
    service = ConfigService(user_config_path=tmp_path / "config.json")
    ffmpeg = MagicMock()
    controller = MainController(config_service=service, ffmpeg_service=ffmpeg)
    configs: list[object] = []
    controller.config_changed.connect(configs.append)
    controller.startup()
    assert len(configs) == 1
    ffmpeg.has_encoder.assert_not_called()
    ffmpeg.has_operational_encoder.assert_not_called()
    probe_job_cls.return_value.start.assert_called_once()


def test_startup_does_not_block_on_encoder_probe(
    qt_app: QCoreApplication,
    tmp_path: Path,
) -> None:
    ffmpeg = MagicMock()
    controller = MainController(ffmpeg_service=ffmpeg)
    assert controller.available_encoder_description() == "Detectando encoder…"
    ffmpeg.has_encoder.assert_not_called()
    ffmpeg.has_operational_encoder.assert_not_called()


def test_encoder_probe_result_updates_description(
    qt_app: QCoreApplication,
    tmp_path: Path,
) -> None:
    controller = MainController(ffmpeg_service=MagicMock())
    descriptions: list[str] = []
    controller.encoder_status_changed.connect(descriptions.append)

    controller._on_encoder_probe_completed("h264_nvenc")
    assert controller.available_encoder_description() == (
        "NVIDIA NVENC disponible (se usará si aplica)"
    )

    controller._on_encoder_probe_completed("h264_qsv")
    assert controller.available_encoder_description() == (
        "Intel Quick Sync disponible (se usará si aplica)"
    )

    controller._on_encoder_probe_completed("h264_amf")
    assert controller.available_encoder_description() == (
        "AMD AMF disponible (se usará si aplica)"
    )

    controller._on_encoder_probe_completed(None)
    assert controller.available_encoder_description() == "CPU (libx264)"
    assert descriptions == [
        "NVIDIA NVENC disponible (se usará si aplica)",
        "Intel Quick Sync disponible (se usará si aplica)",
        "AMD AMF disponible (se usará si aplica)",
        "CPU (libx264)",
    ]


def test_encoder_probe_failure_keeps_cpu_fallback(
    qt_app: QCoreApplication,
    tmp_path: Path,
) -> None:
    controller = MainController(ffmpeg_service=MagicMock())
    controller._on_encoder_probe_failed("probe timeout")
    assert "CPU (libx264)" in controller.available_encoder_description()


def test_select_input_rejects_non_mp4(qt_app: QCoreApplication, tmp_path: Path) -> None:
    controller = MainController(ffmpeg_service=MagicMock())
    errors: list[str] = []
    controller.probe_failed.connect(errors.append)
    controller.select_input(tmp_path / "clip.avi")
    assert errors
    assert controller.media is None


@patch("app.application.controllers.main_controller.ProbeMediaJob")
def test_select_input_starts_probe(
    probe_cls: MagicMock,
    qt_app: QCoreApplication,
    tmp_path: Path,
) -> None:
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"x")
    job = MagicMock()
    probe_cls.return_value = job

    controller = MainController(ffmpeg_service=MagicMock())
    controller.select_input(video)
    job.start.assert_called_once()


def test_set_preset_updates_config(qt_app: QCoreApplication, tmp_path: Path) -> None:
    service = ConfigService(user_config_path=tmp_path / "config.json")
    controller = MainController(config_service=service, ffmpeg_service=MagicMock())
    controller.set_preset(SilencePreset.AGGRESSIVE)
    assert controller.config.silence_preset is SilencePreset.AGGRESSIVE


def test_on_probe_completed_sets_media(qt_app: QCoreApplication) -> None:
    controller = MainController(ffmpeg_service=MagicMock())
    media = MediaInfo(
        path="C:/v.mp4",
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )
    loaded: list[MediaInfo] = []
    controller.media_loaded.connect(loaded.append)
    controller._on_probe_completed(media)
    assert controller.media == media
    assert loaded == [media]
