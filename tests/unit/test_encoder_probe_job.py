from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QCoreApplication

from app.application.jobs.encoder_probe_job import EncoderProbeJob


@pytest.fixture(scope="module")
def qt_app() -> QCoreApplication:
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


def _job_for(ffmpeg: MagicMock) -> EncoderProbeJob:
    return EncoderProbeJob(ffmpeg_service=ffmpeg)


def test_probe_job_reports_nvenc(qt_app: QCoreApplication) -> None:
    ffmpeg = MagicMock()
    ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_nvenc"
    job = _job_for(ffmpeg)
    results: list[object] = []
    job.completed.connect(results.append)

    job.run()

    assert results == ["h264_nvenc"]


def test_probe_job_reports_qsv_when_no_nvenc(qt_app: QCoreApplication) -> None:
    ffmpeg = MagicMock()
    ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_qsv"
    job = _job_for(ffmpeg)
    results: list[object] = []
    job.completed.connect(results.append)

    job.run()

    assert results == ["h264_qsv"]


def test_probe_job_reports_amf_when_no_nvenc_or_qsv(qt_app: QCoreApplication) -> None:
    ffmpeg = MagicMock()
    ffmpeg.has_operational_encoder.side_effect = lambda name: name == "h264_amf"
    job = _job_for(ffmpeg)
    results: list[object] = []
    job.completed.connect(results.append)

    job.run()

    assert results == ["h264_amf"]


def test_probe_job_reports_unavailable(qt_app: QCoreApplication) -> None:
    ffmpeg = MagicMock()
    ffmpeg.has_operational_encoder.return_value = False
    job = _job_for(ffmpeg)
    results: list[object] = []
    job.completed.connect(results.append)

    job.run()

    assert results == [None]


def test_probe_job_reports_timeout_without_raising(qt_app: QCoreApplication) -> None:
    ffmpeg = MagicMock()
    ffmpeg.has_operational_encoder.side_effect = TimeoutError("probe timed out")
    job = _job_for(ffmpeg)
    failures: list[str] = []
    job.failed.connect(failures.append)

    job.run()

    assert failures == ["probe timed out"]
