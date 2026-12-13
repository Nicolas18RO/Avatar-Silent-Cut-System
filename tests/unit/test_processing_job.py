from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer

from app.application.jobs.processing_job import ProcessingJob
from app.application.use_cases.process_video import ProcessVideoUseCase
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.processing_result import ProcessingResult
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.rules.errors import CancellationError


@pytest.fixture(scope="module")
def qt_app() -> QCoreApplication:
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


def _settings() -> ProcessingSettings:
    return ProcessingSettings(
        silence_threshold_db=-30.0,
        minimum_silence_duration=0.5,
        pre_margin=0.1,
        post_margin=0.1,
        preset=SilencePreset.RECOMMENDED,
        performance_mode=PerformanceMode.BALANCED,
        output_directory=None,
        prevent_sleep=True,
    )


def _run_job(job: ProcessingJob, qt_app: QCoreApplication, timeout_ms: int = 5000) -> None:
    loop = QEventLoop()
    timed_out = False

    def on_timeout() -> None:
        nonlocal timed_out
        timed_out = True
        loop.quit()

    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(on_timeout)
    timer.start(timeout_ms)

    for signal in (job.completed, job.cancelled, job.failed):
        signal.connect(loop.quit)

    job.start()
    loop.exec()
    timer.stop()
    job.wait(timeout_ms)
    assert not timed_out, "ProcessingJob did not finish within timeout"
    qt_app.processEvents()


def test_processing_job_emits_completed(qt_app: QCoreApplication, tmp_path: Path) -> None:
    expected = ProcessingResult(
        input_path=str(tmp_path / "in.mp4"),
        output_path=str(tmp_path / "out.mp4"),
        original_duration=10.0,
        final_duration=9.0,
        removed_duration=1.0,
        processing_time=1.0,
        encoder="libx264",
    )
    use_case = MagicMock(spec=ProcessVideoUseCase)
    use_case.execute.return_value = expected

    job = ProcessingJob(tmp_path / "in.mp4", _settings(), use_case=use_case)
    results: list[ProcessingResult] = []
    job.completed.connect(results.append)
    _run_job(job, qt_app)
    assert results == [expected]


def test_processing_job_emits_cancelled(qt_app: QCoreApplication, tmp_path: Path) -> None:
    use_case = MagicMock()
    use_case.execute.side_effect = CancellationError("cancelled")

    job = ProcessingJob(tmp_path / "in.mp4", _settings(), use_case=use_case)
    cancelled: list[object] = []
    job.cancelled.connect(lambda: cancelled.append(True))
    job.run()
    assert cancelled == [True]
