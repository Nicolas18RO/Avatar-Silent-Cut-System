from __future__ import annotations

import os
from pathlib import Path

from app.domain.models.media_info import MediaInfo
from app.domain.rules.errors import ProcessingError, ValidationError
from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService


class MediaValidator:
    """Validates local MP4 inputs before processing."""

    def __init__(self, ffprobe_service: FFprobeService | None = None) -> None:
        self._ffprobe = ffprobe_service or FFprobeService()

    def validate_and_probe(self, input_path: str | Path) -> MediaInfo:
        path = Path(input_path)
        self._validate_path(path)

        try:
            media_info = self._ffprobe.probe(path)
        except FileNotFoundError as exc:
            msg = "FFprobe no está disponible. Verifica la instalación de FFmpeg."
            raise ValidationError(msg) from exc
        except ProcessingError as exc:
            msg = f"No se pudo leer el archivo de video: {path.name}"
            raise ValidationError(msg) from exc

        if not media_info.has_audio:
            msg = "El video no contiene una pista de audio utilizable."
            raise ValidationError(msg)

        if media_info.duration <= 0:
            msg = "No se pudo determinar la duración del video."
            raise ValidationError(msg)

        return media_info

    def _validate_path(self, path: Path) -> None:
        if not path.exists():
            msg = f"El archivo no existe: {path.name}"
            raise ValidationError(msg)

        if not path.is_file():
            msg = f"La ruta no es un archivo válido: {path.name}"
            raise ValidationError(msg)

        if path.suffix.lower() != ".mp4":
            msg = "Solo se admiten archivos .mp4"
            raise ValidationError(msg)

        if not os.access(path, os.R_OK):
            msg = f"No se puede leer el archivo: {path.name}"
            raise ValidationError(msg)
