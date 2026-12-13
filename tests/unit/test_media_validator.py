from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.application.services.media_validator import MediaValidator
from app.domain.models.media_info import MediaInfo
from app.domain.rules.errors import ProcessingError, ValidationError
from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService


@pytest.fixture
def valid_media_info() -> MediaInfo:
    return MediaInfo(
        path="C:/videos/sample.mp4",
        duration=60.0,
        width=1280,
        height=720,
        fps=30.0,
        video_codec="h264",
        audio_codec="aac",
        has_audio=True,
    )


def test_validate_rejects_missing_file() -> None:
    validator = MediaValidator(ffprobe_service=MagicMock(spec=FFprobeService))
    with pytest.raises(ValidationError, match="no existe"):
        validator.validate_and_probe("C:/missing/file.mp4")


def test_validate_rejects_non_mp4(tmp_path: Path) -> None:
    file_path = tmp_path / "clip.avi"
    file_path.write_text("fake", encoding="utf-8")
    validator = MediaValidator(ffprobe_service=MagicMock(spec=FFprobeService))
    with pytest.raises(ValidationError, match=".mp4"):
        validator.validate_and_probe(file_path)


def test_validate_rejects_no_audio(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.mp4"
    file_path.write_bytes(b"\x00")
    ffprobe = MagicMock(spec=FFprobeService)
    ffprobe.probe.return_value = MediaInfo(
        path=str(file_path),
        duration=60.0,
        width=1280,
        height=720,
        fps=30.0,
        video_codec="h264",
        audio_codec=None,
        has_audio=False,
    )
    validator = MediaValidator(ffprobe_service=ffprobe)
    with pytest.raises(ValidationError, match="pista de audio"):
        validator.validate_and_probe(file_path)


def test_validate_success(tmp_path: Path, valid_media_info: MediaInfo) -> None:
    file_path = tmp_path / "sample.mp4"
    file_path.write_bytes(b"\x00")
    ffprobe = MagicMock(spec=FFprobeService)
    ffprobe.probe.return_value = MediaInfo(
        path=str(file_path),
        duration=valid_media_info.duration,
        width=valid_media_info.width,
        height=valid_media_info.height,
        fps=valid_media_info.fps,
        video_codec=valid_media_info.video_codec,
        audio_codec=valid_media_info.audio_codec,
        has_audio=True,
    )
    validator = MediaValidator(ffprobe_service=ffprobe)
    result = validator.validate_and_probe(file_path)
    assert result.has_audio is True
    ffprobe.probe.assert_called_once_with(file_path)


def test_validate_maps_ffprobe_failure(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.mp4"
    file_path.write_bytes(b"\x00")
    ffprobe = MagicMock(spec=FFprobeService)
    ffprobe.probe.side_effect = ProcessingError("broken")
    validator = MediaValidator(ffprobe_service=ffprobe)
    with pytest.raises(ValidationError, match="No se pudo leer"):
        validator.validate_and_probe(file_path)
