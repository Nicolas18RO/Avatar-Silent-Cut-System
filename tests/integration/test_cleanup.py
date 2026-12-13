"""Cleanup and cancellation integration tests."""

from __future__ import annotations

import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest

from app.application.services.config_service import ConfigService
from app.application.use_cases.process_video import ProcessVideoUseCase
from app.domain.rules.errors import CancellationError
from app.infrastructure.ffmpeg.cancellation import CancellationToken
from app.infrastructure.filesystem.job_workspace import JobWorkspace, cleanup_abandoned_workspaces
from tests.media_engine import media_engine_available


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_workspace_removed_after_successful_processing(
    sample_mp4: Path,
    tmp_path: Path,
) -> None:
    config = ConfigService().load_defaults()
    settings = replace(
        config.to_processing_settings(),
        output_directory=str(tmp_path),
    )

    ProcessVideoUseCase().execute(sample_mp4, settings)

    root = JobWorkspace.workspace_root()
    if root.exists():
        assert not any(root.iterdir())


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_cancellation_does_not_leave_active_workspace(
    sample_mp4: Path,
    tmp_path: Path,
) -> None:
    config = ConfigService().load_defaults()
    settings = replace(
        config.to_processing_settings(),
        output_directory=str(tmp_path),
    )
    token = CancellationToken()

    def cancel_after_delay() -> None:
        time.sleep(0.05)
        token.cancel()

    timer = threading.Thread(target=cancel_after_delay, daemon=True)
    timer.start()

    with pytest.raises(CancellationError):
        ProcessVideoUseCase().execute(sample_mp4, settings, cancel_token=token)

    timer.join(timeout=2.0)
    root = JobWorkspace.workspace_root()
    if root.exists():
        assert not any(root.iterdir())


def test_startup_cleanup_removes_stale_workspace(tmp_path: Path) -> None:
    root = tmp_path / "SilentCut"
    root.mkdir(parents=True)
    stale = root / "job_crash_simulation"
    stale.mkdir()
    (stale / "segments").mkdir()

    import os

    os.utime(stale, (0.0, 0.0))

    removed = cleanup_abandoned_workspaces(root, min_age_seconds=1.0)
    assert removed == 1
    assert not stale.exists()
