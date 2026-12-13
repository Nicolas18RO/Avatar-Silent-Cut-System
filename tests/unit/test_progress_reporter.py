import time

import pytest

from app.application.services.progress_reporter import ProgressReporter
from app.domain.enums.processing_stage import ProcessingStage
from app.domain.models.processing_progress import ProcessingProgress
from app.domain.rules.errors import CancellationError
from app.infrastructure.ffmpeg.cancellation import CancellationToken


def test_progress_reporter_emits_stage_checkpoints() -> None:
    events: list[ProcessingProgress] = []
    reporter = ProgressReporter(events.append, None)
    reporter.checkpoint(ProcessingStage.VALIDATING)
    reporter.checkpoint(ProcessingStage.DETECTING)
    assert events[0].stage == ProcessingStage.VALIDATING.value
    assert events[1].stage == ProcessingStage.DETECTING.value


def test_progress_reporter_elapsed_is_non_negative() -> None:
    events: list[ProcessingProgress] = []
    reporter = ProgressReporter(events.append, None, started=time.monotonic())
    reporter.checkpoint(ProcessingStage.VALIDATING)
    reporter.checkpoint(ProcessingStage.ENCODING, encoder="libx264")
    reporter.complete()
    assert all(event.elapsed >= 0 for event in events)


def test_progress_reporter_report_encoding_preserves_elapsed() -> None:
    events: list[ProcessingProgress] = []
    reporter = ProgressReporter(events.append, None, started=time.monotonic())
    reporter.report_encoding(
        ProcessingProgress(
            stage=ProcessingStage.ENCODING.value,
            percent=50.0,
            elapsed=12.5,
            encoder="libx264",
        )
    )
    assert events[0].elapsed == 12.5


def test_progress_reporter_raises_on_cancelled_token() -> None:
    token = CancellationToken()
    token.cancel()
    reporter = ProgressReporter(None, token)
    with pytest.raises(CancellationError):
        reporter.checkpoint(ProcessingStage.PLANNING)
