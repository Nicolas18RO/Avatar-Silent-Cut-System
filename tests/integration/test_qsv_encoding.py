from __future__ import annotations

import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from app.application.use_cases.process_video import ProcessVideoUseCase
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService
from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService
from tests.media_engine import ffmpeg_path, media_engine_available


@pytest.mark.integration
@pytest.mark.skipif(
    not media_engine_available(),
    reason="FFmpeg/FFprobe not available (bundled or PATH)",
)
def test_qsv_encodes_real_media_when_operational(tmp_path: Path) -> None:
    ffmpeg = FFmpegService()
    if not ffmpeg.has_operational_encoder("h264_qsv"):
        pytest.skip("h264_qsv is not operational on this machine")

    source = tmp_path / "qsv_source.mp4"
    command = [
        ffmpeg_path(),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=duration=4:size=640x360:rate=30",
        "-f",
        "lavfi",
        "-i",
        r"aevalsrc=if(lt(mod(t\,2)\,1)\,0.6*sin(2*PI*440*t)\,0):s=48000:d=4",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        str(source),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        pytest.skip(f"Could not generate test media: {completed.stderr}")

    from app.application.services.config_service import ConfigService

    config = ConfigService().load_defaults()
    settings = replace(
        config.to_processing_settings(),
        output_directory=str(tmp_path / "out"),
    )
    result = ProcessVideoUseCase().execute(source, settings)

    output = Path(result.output_path)
    probed = FFprobeService().probe(output)
    assert output.exists()
    assert probed.has_audio is True
    assert probed.video_codec == "h264"
    assert result.encoder == "h264_qsv"
    assert result.encoder_fallback_reason is None
