"""End-to-end pipeline: input MP4 → process → valid output, original untouched."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from app.application.services.config_service import ConfigService
from app.application.use_cases.process_video import ProcessVideoUseCase
from app.domain.enums.silence_preset import SilencePreset
from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService
from app.infrastructure.filesystem.job_workspace import JobWorkspace, cleanup_abandoned_workspaces
from tests.media_engine import media_engine_available


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_e2e_process_preserves_input_and_output_quality(
    sample_mp4: Path,
    tmp_path: Path,
) -> None:
    input_path = tmp_path / "Cinnamon.mp4"
    shutil.copy2(sample_mp4, input_path)
    before = input_path.read_bytes()

    config = ConfigService().load_defaults()
    settings = replace(
        config.to_processing_settings(),
        output_directory=str(tmp_path / "output"),
        preset=SilencePreset.RECOMMENDED,
    )

    workspace_root = tmp_path / "SilentCut"
    cleanup_abandoned_workspaces(workspace_root, min_age_seconds=0.0)

    result = ProcessVideoUseCase().execute(input_path, settings)

    assert input_path.read_bytes() == before
    assert input_path.name == "Cinnamon.mp4"

    output = Path(result.output_path)
    assert output.exists()
    assert output.name == "SilenCut_Avatar_Cinnamon.mp4"
    assert result.original_duration > 0
    assert result.final_duration > 0
    assert 0 <= result.final_duration <= result.original_duration + 0.25
    assert result.removed_duration >= 0
    assert result.processing_time >= 0

    probed = FFprobeService().probe(output)
    source = FFprobeService().probe(input_path)
    assert probed.width == source.width
    assert probed.height == source.height
    assert probed.has_audio is True
    assert probed.fps == pytest.approx(source.fps, rel=0.01)

    root = JobWorkspace.workspace_root()
    if root.exists():
        assert not any(root.glob("job_*"))


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_e2e_custom_preset_runs(sample_mp4: Path, tmp_path: Path) -> None:
    config = ConfigService().load_defaults()
    settings = replace(
        config.to_processing_settings(),
        output_directory=str(tmp_path),
        preset=SilencePreset.CUSTOM,
        silence_threshold_db=-28.0,
        minimum_silence_duration=0.4,
    )

    result = ProcessVideoUseCase().execute(sample_mp4, settings)
    assert Path(result.output_path).exists()
