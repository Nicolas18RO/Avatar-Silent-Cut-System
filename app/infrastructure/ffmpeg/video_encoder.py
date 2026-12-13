from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

from app.domain.enums.encoder_mode import EncoderMode
from app.domain.enums.processing_stage import ProcessingStage
from app.domain.models.encoder_selection import EncoderSelection
from app.domain.models.keep_interval import KeepInterval
from app.domain.models.media_info import MediaInfo
from app.domain.models.processing_progress import ProcessingProgress
from app.domain.rules.errors import CancellationError, ProcessingError, ValidationError
from app.infrastructure.ffmpeg.cancellation import CancellationToken
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService, ProgressCallback
from app.infrastructure.ffmpeg.filter_builder import build_trim_concat_filter


class VideoEncoder:
    def __init__(self, ffmpeg_service: FFmpegService | None = None) -> None:
        self._ffmpeg = ffmpeg_service or FFmpegService()

    def encode(
        self,
        media_info: MediaInfo,
        keep_intervals: list[KeepInterval],
        output_path: Path,
        selection: EncoderSelection,
        *,
        timeout: float | None = None,
        cancel_token: CancellationToken | None = None,
        progress_callback: Callable[[ProcessingProgress], None] | None = None,
    ) -> str:
        if not keep_intervals:
            msg = "Cannot encode without keep intervals"
            raise ValidationError(msg)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        if selection.mode is EncoderMode.STREAM_COPY:
            encoder_label = "stream_copy"
        else:
            encoder_label = selection.video_encoder

        wrapped_callback: ProgressCallback | None = None
        if progress_callback is not None:

            def wrapped_callback(progress: ProcessingProgress) -> None:
                progress_callback(
                    ProcessingProgress(
                        stage=ProcessingStage.ENCODING.value,
                        percent=progress.percent,
                        elapsed=progress.elapsed,
                        speed=progress.speed,
                        encoder=encoder_label,
                    )
                )

        if selection.mode is EncoderMode.STREAM_COPY:
            return self._stream_copy(
                Path(media_info.path),
                output_path,
                selection,
                media_info.duration,
                cancel_token=cancel_token,
                progress_callback=wrapped_callback,
            )

        return self._reencode(
            Path(media_info.path),
            keep_intervals,
            output_path,
            selection,
            media_info.duration,
            timeout=timeout or max(300.0, media_info.duration * 8),
            cancel_token=cancel_token,
            progress_callback=wrapped_callback,
            encoder_label=encoder_label,
        )

    def _stream_copy(
        self,
        input_path: Path,
        output_path: Path,
        selection: EncoderSelection,
        duration: float,
        *,
        cancel_token: CancellationToken | None,
        progress_callback: ProgressCallback | None,
    ) -> str:
        args = [
            "-hide_banner",
            "-y",
            "-i",
            str(input_path),
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-c:v",
            selection.video_encoder,
            "-c:a",
            selection.audio_encoder,
            str(output_path),
        ]
        result = self._ffmpeg.run_with_progress(
            args,
            stage=ProcessingStage.ENCODING.value,
            duration=duration,
            progress_callback=progress_callback,
            cancel_token=cancel_token,
            encoder="stream_copy",
            timeout=600.0,
        )
        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled")
        if result.returncode != 0:
            detail = result.stderr.strip() or "stream copy failed"
            msg = f"FFmpeg stream copy failed: {detail}"
            raise ProcessingError(
                msg,
                stage=ProcessingStage.ENCODING.value,
                selected_encoder="stream_copy",
                failed_encoder="stream_copy",
                exit_code=result.returncode,
                command=self._ffmpeg.describe_command(args),
            )
        return "stream_copy"

    def _reencode(
        self,
        input_path: Path,
        keep_intervals: list[KeepInterval],
        output_path: Path,
        selection: EncoderSelection,
        duration: float,
        *,
        timeout: float,
        cancel_token: CancellationToken | None,
        progress_callback: ProgressCallback | None,
        encoder_label: str,
    ) -> str:
        filter_graph = build_trim_concat_filter(keep_intervals)
        args = [
            "-hide_banner",
            "-y",
            "-i",
            str(input_path),
            "-filter_complex",
            filter_graph,
            "-map",
            "[outv]",
            "-map",
            "[outa]",
            "-c:v",
            selection.video_encoder,
            *selection.video_args,
            "-c:a",
            selection.audio_encoder,
            *selection.audio_args,
            "-movflags",
            "+faststart",
            str(output_path),
        ]
        result = self._ffmpeg.run_with_progress(
            args,
            stage=ProcessingStage.ENCODING.value,
            duration=duration,
            progress_callback=progress_callback,
            cancel_token=cancel_token,
            encoder=encoder_label,
            timeout=timeout,
        )
        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled")
        if result.returncode != 0:
            detail = result.stderr.strip() or "re-encode failed"
            msg = f"FFmpeg encoding failed: {detail}"
            raise ProcessingError(
                msg,
                stage=ProcessingStage.ENCODING.value,
                selected_encoder=encoder_label,
                failed_encoder=selection.video_encoder,
                exit_code=result.returncode,
                command=self._ffmpeg.describe_command(args),
            )

        if not output_path.exists() or output_path.stat().st_size == 0:
            msg = "FFmpeg did not produce a valid output file"
            raise ProcessingError(
                msg,
                stage=ProcessingStage.ENCODING.value,
                selected_encoder=encoder_label,
                failed_encoder=selection.video_encoder,
                exit_code=result.returncode,
                command=self._ffmpeg.describe_command(args),
            )

        return selection.video_encoder

    @staticmethod
    def move_output(temp_output: Path, final_output: Path) -> None:
        final_output.parent.mkdir(parents=True, exist_ok=True)
        if final_output.exists():
            msg = f"Refusing to overwrite existing output: {final_output}"
            raise ProcessingError(msg, stage=ProcessingStage.FINALIZING.value)
        shutil.move(str(temp_output), str(final_output))
