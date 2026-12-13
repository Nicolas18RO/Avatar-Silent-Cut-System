"""Stress tests — run with: pytest tests/integration/test_stress.py -m stress -v"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from app.application.services.config_service import ConfigService
from app.application.use_cases.process_video import ProcessVideoUseCase
from tests.media_engine import media_engine_available


@pytest.mark.integration
@pytest.mark.stress
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_sequential_processing_three_runs(sample_mp4: Path, tmp_path: Path) -> None:
    config = ConfigService().load_defaults()
    use_case = ProcessVideoUseCase()

    for index in range(3):
        output_dir = tmp_path / f"run_{index}"
        output_dir.mkdir()
        settings = replace(
            config.to_processing_settings(),
            output_directory=str(output_dir),
        )
        result = use_case.execute(sample_mp4, settings)
        assert Path(result.output_path).exists()
        assert result.processing_time >= 0
