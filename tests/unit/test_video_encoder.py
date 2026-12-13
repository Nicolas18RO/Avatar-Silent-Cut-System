from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.domain.enums.encoder_mode import EncoderMode
from app.domain.models.encoder_selection import EncoderSelection
from app.domain.models.keep_interval import KeepInterval
from app.domain.models.media_info import MediaInfo
from app.domain.rules.encoding_params import selection_for_stream_copy
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService
from app.infrastructure.ffmpeg.subprocess_runner import ProcessResult
from app.infrastructure.ffmpeg.video_encoder import VideoEncoder


@pytest.fixture
def media_info(tmp_path: Path) -> MediaInfo:
    video = tmp_path / "in.mp4"
    video.write_bytes(b"\x00")
    return MediaInfo(
        path=str(video),
        duration=10.0,
        width=640,
        height=360,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )


def test_encode_stream_copy_invokes_ffmpeg(
    media_info: MediaInfo,
    tmp_path: Path,
) -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.run_with_progress.return_value = ProcessResult(returncode=0, stdout="", stderr="")
    encoder = VideoEncoder(ffmpeg_service=ffmpeg)
    output = tmp_path / "out.mp4"
    output.write_bytes(b"ok")

    label = encoder.encode(
        media_info,
        [KeepInterval(start=0.0, end=10.0)],
        output,
        selection_for_stream_copy(),
    )
    assert label == "stream_copy"
    ffmpeg.run_with_progress.assert_called_once()


def test_encode_reencode_builds_filter_complex(
    media_info: MediaInfo,
    tmp_path: Path,
) -> None:
    ffmpeg = MagicMock(spec=FFmpegService)
    ffmpeg.run_with_progress.return_value = ProcessResult(returncode=0, stdout="", stderr="")
    encoder = VideoEncoder(ffmpeg_service=ffmpeg)
    output = tmp_path / "out.mp4"
    output.write_bytes(b"ok")

    selection = EncoderSelection(
        mode=EncoderMode.CPU,
        video_encoder="libx264",
        video_args=("-preset", "medium", "-crf", "23"),
        audio_encoder="aac",
        audio_args=("-b:a", "192k"),
    )
    keep = [KeepInterval(start=0.0, end=5.0), KeepInterval(start=6.0, end=10.0)]
    label = encoder.encode(media_info, keep, output, selection)
    assert label == "libx264"
    args = ffmpeg.run_with_progress.call_args[0][0]
    filter_index = args.index("-filter_complex")
    assert "concat=n=2" in args[filter_index + 1]
