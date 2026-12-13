from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app import __version__

_URL_CREDENTIALS = re.compile(r"(://)[^/\s:@]+:[^/\s@]+@")
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(password|passwd|token|secret|api[_-]?key)=([^\s&]+)"
)


def sanitize_command(command: str) -> str:
    """Mask credentials if a future command ever carries a URL or secret."""
    sanitized = _URL_CREDENTIALS.sub(r"\1***@", command)
    return _SECRET_ASSIGNMENT.sub(r"\1=***", sanitized)


@dataclass(frozen=True, slots=True)
class ErrorLogEntry:
    timestamp: str
    app_version: str
    level: str
    message: str
    context: str
    technical_detail: str
    ffmpeg_version: str | None = None
    ffprobe_version: str | None = None
    encoder: str | None = None
    command: str | None = None
    config_snapshot: dict[str, Any] | None = None
    stage: str | None = None
    selected_encoder: str | None = None
    failed_encoder: str | None = None
    final_encoder: str | None = None
    fallback_used: bool = False
    fallback_reason: str | None = None
    exit_code: int | None = None


class ErrorLogger:
    def __init__(self, log_dir: Path) -> None:
        self._log_dir = log_dir

    @property
    def log_dir(self) -> Path:
        return self._log_dir

    def log_error(
        self,
        message: str,
        *,
        context: str = "",
        technical_detail: str = "",
        ffmpeg_version: str | None = None,
        ffprobe_version: str | None = None,
        encoder: str | None = None,
        command: str | None = None,
        config_snapshot: dict[str, Any] | None = None,
        stage: str | None = None,
        selected_encoder: str | None = None,
        failed_encoder: str | None = None,
        final_encoder: str | None = None,
        fallback_used: bool = False,
        fallback_reason: str | None = None,
        exit_code: int | None = None,
    ) -> Path:
        return self.log_event(
            message,
            level="error",
            context=context,
            technical_detail=technical_detail,
            ffmpeg_version=ffmpeg_version,
            ffprobe_version=ffprobe_version,
            encoder=encoder,
            command=command,
            config_snapshot=config_snapshot,
            stage=stage,
            selected_encoder=selected_encoder,
            failed_encoder=failed_encoder,
            final_encoder=final_encoder,
            fallback_used=fallback_used,
            fallback_reason=fallback_reason,
            exit_code=exit_code,
        )

    def log_event(
        self,
        message: str,
        *,
        level: str = "info",
        context: str = "",
        technical_detail: str = "",
        ffmpeg_version: str | None = None,
        ffprobe_version: str | None = None,
        encoder: str | None = None,
        command: str | None = None,
        config_snapshot: dict[str, Any] | None = None,
        stage: str | None = None,
        selected_encoder: str | None = None,
        failed_encoder: str | None = None,
        final_encoder: str | None = None,
        fallback_used: bool = False,
        fallback_reason: str | None = None,
        exit_code: int | None = None,
    ) -> Path:
        entry = ErrorLogEntry(
            timestamp=datetime.now(tz=UTC).isoformat(),
            app_version=__version__,
            level=level,
            message=message,
            context=context,
            technical_detail=technical_detail,
            ffmpeg_version=ffmpeg_version,
            ffprobe_version=ffprobe_version,
            encoder=encoder,
            command=sanitize_command(command) if command else None,
            config_snapshot=config_snapshot,
            stage=stage,
            selected_encoder=selected_encoder,
            failed_encoder=failed_encoder,
            final_encoder=final_encoder,
            fallback_used=fallback_used,
            fallback_reason=fallback_reason,
            exit_code=exit_code,
        )
        return self._write_entry(entry)

    def _write_entry(self, entry: ErrorLogEntry) -> Path:
        self._log_dir.mkdir(parents=True, exist_ok=True)
        stamp = entry.timestamp.replace(":", "-").replace("+", "_")
        prefix = "error" if entry.level == "error" else "log"
        path = self._log_dir / f"{prefix}_{stamp}.json"
        path.write_text(
            json.dumps(asdict(entry), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return path
