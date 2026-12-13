from __future__ import annotations

from pathlib import Path

from app.domain.models.media_info import MediaInfo
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.models.silence_interval import SilenceInterval
from app.domain.rules.errors import CancellationError, ProcessingError
from app.infrastructure.ffmpeg.cancellation import CancellationToken
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService


class SilenceDetector:
    def __init__(self, ffmpeg_service: FFmpegService | None = None) -> None:
        self._ffmpeg = ffmpeg_service or FFmpegService()

    def detect(
        self,
        media_info: MediaInfo,
        settings: ProcessingSettings,
        *,
        cancel_token: CancellationToken | None = None,
    ) -> list[SilenceInterval]:
        if not media_info.has_audio:
            msg = "Cannot detect silence without an audio track"
            raise ProcessingError(msg)
        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled")

        filter_expr = (
            f"silencedetect=noise={settings.silence_threshold_db}dB:"
            f"d={settings.minimum_silence_duration}"
        )
        input_path = Path(media_info.path)
        args = [
            "-hide_banner",
            "-nostats",
            "-i",
            str(input_path),
            "-map",
            "0:a:0",
            "-af",
            filter_expr,
            "-f",
            "null",
            "-",
        ]
        result = self._ffmpeg.run(
            args,
            timeout=max(300.0, media_info.duration * 4),
            cancel_token=cancel_token,
        )
        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled")
        if result.returncode != 0:
            detail = result.stderr.strip() or "unknown FFmpeg error"
            msg = f"Silence detection failed: {detail}"
            raise ProcessingError(
                msg,
                stage="detecting",
                exit_code=result.returncode,
                command=self._ffmpeg.describe_command(args),
            )

        from app.infrastructure.ffmpeg.parsers import parse_silencedetect_output

        pairs = parse_silencedetect_output(result.stderr)
        return [
            SilenceInterval(start=start, end=end, duration=end - start)
            for start, end in pairs
            if end >= start
        ]
