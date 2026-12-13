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
def test_amf_reports_real_capability(tmp_path: Path) -> None:
    ffmpeg = FFmpegService()
    assert ffmpeg.has_encoder("h264_amf") is True

    operational = ffmpeg.has_operational_encoder("h264_amf")
    if not operational:
        detail = ffmpeg.encoder_probe_detail("h264_amf")
        assert detail
        assert any(
            marker in detail.lower()
            for marker in ("amf", "driver", "hardware", "open")
        )
        return

    from app.application.services.encoder_strategy import EncoderStrategy

    if EncoderStrategy(ffmpeg).detect_hardware_encoder() != "h264_amf":
        pytest.skip("Another hardware encoder has priority on this machine")

    source = tmp_path / "amf_source.mp4"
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
    assert result.encoder == "h264_amf"
    assert result.encoder_fallback_reason is None
