from app.application.services.user_error_messages import user_error_body, user_error_title
from app.presentation.formatters import format_duration, format_resolution
from app.presentation.stage_labels import encoder_display_name


def test_encoder_display_name_labels_qsv() -> None:
    assert encoder_display_name("h264_qsv") == "Intel Quick Sync"
    assert encoder_display_name("h264_nvenc") == "NVIDIA NVENC"
    assert encoder_display_name("h264_amf") == "AMD AMF"
    assert encoder_display_name("libx264") == "CPU (libx264)"


def test_format_duration() -> None:
    assert format_duration(0) == "00:00"
    assert format_duration(65) == "01:05"
    assert format_duration(3661) == "01:01:01"


def test_format_resolution() -> None:
    assert format_resolution(1920, 1080) == "1920×1080"


def test_user_error_body_maps_audio() -> None:
    body = user_error_body("No audio track found")
    assert "audio" in body.lower() or "pista" in body.lower()


def test_user_error_title() -> None:
    assert user_error_title() == "No se pudo procesar el video"


def test_user_error_body_maps_missing_ffmpeg() -> None:
    body = user_error_body("FFmpeg not found in bundled resources or system PATH")
    assert "FFmpeg" in body


def test_user_error_body_maps_gpu_driver_failure() -> None:
    body = user_error_body("Cannot load nvcuda.dll: No capable devices found")
    assert "NVIDIA" in body
    assert "CPU" in body


def test_user_error_body_maps_qsv_driver_failure() -> None:
    body = user_error_body("Error initializing an internal MFX session")
    assert "Intel" in body
    assert "CPU" in body


def test_user_error_body_maps_amf_driver_failure() -> None:
    body = user_error_body("DLL amfrt64.dll failed to open")
    assert "AMD" in body
    assert "CPU" in body


def test_user_error_body_maps_incompatible_encoder() -> None:
    body = user_error_body("Unknown encoder 'h264_nvenc'")
    assert "encoder" in body.lower()


def test_user_error_body_maps_disk_full() -> None:
    body = user_error_body("No space left on device")
    assert "espacio" in body.lower()


def test_user_error_body_maps_timeout() -> None:
    body = user_error_body("Subprocess timed out after 300 seconds")
    assert "demasiado" in body.lower()


def test_user_error_body_maps_invalid_input() -> None:
    body = user_error_body("moov atom not found")
    assert ".mp4" in body
