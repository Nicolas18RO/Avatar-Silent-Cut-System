from __future__ import annotations

from pathlib import Path

from app.domain.models.media_info import MediaInfo
from app.domain.rules.errors import ProcessingError
from app.infrastructure.ffmpeg.binary_paths import resolve_ffprobe_path
from app.infrastructure.ffmpeg.parsers import parse_ffprobe_json
from app.infrastructure.ffmpeg.subprocess_runner import SubprocessRunner


class FFprobeService:
    def __init__(
        self,
        runner: SubprocessRunner | None = None,
        ffprobe_path: Path | None = None,
    ) -> None:
        self._runner = runner or SubprocessRunner()
        self._ffprobe_path = ffprobe_path

    def probe(self, input_path: Path) -> MediaInfo:
        ffprobe = self._ffprobe_path or resolve_ffprobe_path()
        command = [
            str(ffprobe),
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(input_path),
        ]
        result = self._runner.run(command, timeout=120.0)
        if result.returncode != 0:
            detail = result.stderr.strip() or result.stdout.strip() or "unknown FFprobe error"
            msg = f"FFprobe failed for {input_path.name}: {detail}"
            raise ProcessingError(msg)

        return parse_ffprobe_json(result.stdout, str(input_path.resolve()))

    def version(self) -> str:
        ffprobe = self._ffprobe_path or resolve_ffprobe_path()
        result = self._runner.run([str(ffprobe), "-version"], timeout=30.0)
        if result.returncode != 0:
            msg = "Could not read FFprobe version"
            raise ProcessingError(msg)
        first_line = result.stdout.splitlines()
        return first_line[0] if first_line else "unknown"
