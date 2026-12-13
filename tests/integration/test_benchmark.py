from pathlib import Path

import pytest

from app.application.services.benchmark_runner import BenchmarkRunner
from app.application.services.config_service import ConfigService
from tests.media_engine import media_engine_available


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_benchmark_integration_with_sample_video(sample_mp4: Path, tmp_path: Path) -> None:
    config = ConfigService().load_defaults()
    settings = config.to_processing_settings()
    output_dir = tmp_path / "benchmark"

    runner = BenchmarkRunner(cpu_crf=28, nvenc_cq=28)
    results, results_path, summary_path = runner.run_and_write(
        [sample_mp4],
        output_dir=output_dir,
        settings=settings,
    )

    assert results_path.exists()
    assert summary_path.exists()
    assert len(results) == 5
    executed = [result for result in results if not result.skipped]
    assert executed
    assert all(result.total_time >= 0 for result in executed)
