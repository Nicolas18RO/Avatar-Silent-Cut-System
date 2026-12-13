from dataclasses import replace
from pathlib import Path

import pytest

from app.application.services.config_service import ConfigService
from app.application.use_cases.process_video import ProcessVideoUseCase
from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService
from tests.media_engine import media_engine_available


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available on PATH",
)
def test_process_video_generates_output(sample_mp4: Path, tmp_path: Path) -> None:
    config = ConfigService().load_defaults()
    settings = replace(
        config.to_processing_settings(),
        output_directory=str(tmp_path / "output"),
    )

    use_case = ProcessVideoUseCase()
    result = use_case.execute(sample_mp4, settings)

    output = Path(result.output_path)
    assert output.exists()
    assert output.name.startswith("SilenCut_Avatar_")
    assert result.original_duration > 0
    assert result.final_duration > 0
    assert result.processing_time >= 0
    assert result.encoder in {"h264_nvenc", "h264_qsv", "libx264", "stream_copy"}

    probed = FFprobeService().probe(output)
    assert probed.has_audio is True
    assert probed.width == 320
    assert probed.height == 240
