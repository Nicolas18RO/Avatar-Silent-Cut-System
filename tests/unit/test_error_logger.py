import json
from pathlib import Path

from app.infrastructure.logging.error_logger import ErrorLogger, sanitize_command


def test_error_logger_writes_json_log(tmp_path: Path) -> None:
    logger = ErrorLogger(tmp_path)
    path = logger.log_error(
        "No se pudo procesar el video",
        context="ProcessingJob#1",
        technical_detail="FFmpeg exit code 1",
        ffmpeg_version="6.1",
        ffprobe_version="6.1",
        encoder="libx264",
        command='ffmpeg -i "sample.mp4" ...',
        config_snapshot={"silence_preset": "recommended"},
    )

    assert path.exists()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["message"] == "No se pudo procesar el video"
    assert payload["context"] == "ProcessingJob#1"
    assert payload["ffmpeg_version"] == "6.1"
    assert payload["command"].startswith("ffmpeg")
    assert payload["app_version"] == "0.1.0"


def test_error_logger_creates_log_directory(tmp_path: Path) -> None:
    log_dir = tmp_path / "nested" / "logs"
    logger = ErrorLogger(log_dir)
    logger.log_error("Test error")
    assert log_dir.exists()
    assert any(log_dir.glob("error_*.json"))


def test_error_logger_records_fallback_metadata(tmp_path: Path) -> None:
    logger = ErrorLogger(tmp_path)
    path = logger.log_error(
        "FFmpeg encoding failed",
        context="processing",
        stage="encoding",
        selected_encoder="h264_nvenc",
        failed_encoder="h264_nvenc",
        final_encoder="libx264",
        fallback_used=True,
        fallback_reason="No capable devices found",
        exit_code=1,
        command="ffmpeg -i input.mp4",
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["level"] == "error"
    assert payload["stage"] == "encoding"
    assert payload["selected_encoder"] == "h264_nvenc"
    assert payload["failed_encoder"] == "h264_nvenc"
    assert payload["final_encoder"] == "libx264"
    assert payload["fallback_used"] is True
    assert payload["fallback_reason"] == "No capable devices found"
    assert payload["exit_code"] == 1


def test_logger_writes_successful_fallback_event(tmp_path: Path) -> None:
    logger = ErrorLogger(tmp_path)
    path = logger.log_event(
        "NVENC falló durante la codificación; se usó CPU",
        level="warning",
        fallback_used=True,
        final_encoder="libx264",
    )

    assert path.name.startswith("log_")
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["level"] == "warning"
    assert payload["fallback_used"] is True


def test_sanitize_command_masks_credentials() -> None:
    command = (
        "ffmpeg -headers 'Authorization: Bearer abc' "
        "-i https://user:pass@example.com/video.mp4?token=secret123"
    )
    sanitized = sanitize_command(command)
    assert "user:pass@" not in sanitized
    assert "secret123" not in sanitized
    assert "***" in sanitized
