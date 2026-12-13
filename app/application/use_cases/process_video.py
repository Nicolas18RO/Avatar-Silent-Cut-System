from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from app.application.services.encoder_strategy import EncoderStrategy
from app.application.services.media_validator import MediaValidator
from app.application.services.output_service import OutputService
from app.application.services.progress_reporter import ProgressReporter
from app.domain.enums.encoder_mode import EncoderMode
from app.domain.enums.processing_stage import ProcessingStage
from app.domain.models.processing_progress import ProcessingProgress
from app.domain.models.processing_result import ProcessingResult
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.planners.segment_planner import SegmentPlanner
from app.domain.rules.encoding_params import selection_for_cpu
from app.domain.rules.errors import CancellationError, ProcessingError
from app.domain.rules.presets import resolve_detection_settings
from app.infrastructure.ffmpeg.cancellation import CancellationToken
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService
from app.infrastructure.ffmpeg.silence_detector import SilenceDetector
from app.infrastructure.ffmpeg.video_encoder import VideoEncoder
from app.infrastructure.filesystem.job_workspace import JobWorkspace

ProgressCallback = Callable[[ProcessingProgress], None]


class ProcessVideoUseCase:
    def __init__(
        self,
        *,
        validator: MediaValidator | None = None,
        silence_detector: SilenceDetector | None = None,
        segment_planner: SegmentPlanner | None = None,
        encoder_strategy: EncoderStrategy | None = None,
        video_encoder: VideoEncoder | None = None,
        output_service: OutputService | None = None,
        ffmpeg_service: FFmpegService | None = None,
    ) -> None:
        self._ffmpeg = ffmpeg_service or FFmpegService()
        self._validator = validator or MediaValidator()
        self._silence_detector = silence_detector or SilenceDetector(self._ffmpeg)
        self._segment_planner = segment_planner or SegmentPlanner()
        self._encoder_strategy = encoder_strategy or EncoderStrategy(self._ffmpeg)
        self._video_encoder = video_encoder or VideoEncoder(self._ffmpeg)
        self._output_service = output_service or OutputService()

    def execute(
        self,
        input_path: str | Path,
        settings: ProcessingSettings,
        *,
        progress_callback: ProgressCallback | None = None,
        cancel_token: CancellationToken | None = None,
    ) -> ProcessingResult:
        started_perf = time.perf_counter()
        started_mono = time.monotonic()
        reporter = ProgressReporter(progress_callback, cancel_token, started=started_mono)
        resolved_settings = resolve_detection_settings(settings)

        reporter.checkpoint(ProcessingStage.VALIDATING)
        media = self._validator.validate_and_probe(input_path)
        reporter.checkpoint(ProcessingStage.ANALYZING)

        reporter.checkpoint(ProcessingStage.DETECTING)
        silences = self._silence_detector.detect(
            media,
            resolved_settings,
            cancel_token=cancel_token,
        )

        reporter.checkpoint(ProcessingStage.PLANNING)
        keep_intervals = self._segment_planner.plan(
            media.duration,
            silences,
            pre_margin=resolved_settings.pre_margin,
            post_margin=resolved_settings.post_margin,
        )

        output_path = self._output_service.resolve_output_path(
            input_path,
            resolved_settings.output_directory,
        )
        selection = self._encoder_strategy.select(
            keep_intervals,
            media.duration,
            resolved_settings,
        )
        encoder_label = EncoderStrategy.encoder_label(selection)

        workspace = JobWorkspace()
        workspace.create()
        temp_output = workspace.path / "output.mp4"

        fallback_reason: str | None = None
        original_encoder_label = encoder_label

        def on_encoding_progress(progress: ProcessingProgress) -> None:
            reporter.report_encoding(progress)

        try:
            reporter.checkpoint(ProcessingStage.ENCODING, encoder=encoder_label)

            try:
                self._video_encoder.encode(
                    media,
                    keep_intervals,
                    temp_output,
                    selection,
                    cancel_token=cancel_token,
                    progress_callback=on_encoding_progress,
                )
            except CancellationError:
                raise
            except ProcessingError as exc:
                hardware_modes = (
                    EncoderMode.NVENC,
                    EncoderMode.QSV,
                    EncoderMode.AMF,
                )
                if selection.mode not in (*hardware_modes, EncoderMode.STREAM_COPY):
                    raise

                if fallback_reason is None:
                    fallback_reason = str(exc)
                failed_encoders: set[str] = set()
                if selection.mode in hardware_modes:
                    failed_encoders.add(selection.video_encoder)
                    self._ffmpeg.mark_encoder_unusable(
                        selection.video_encoder,
                        fallback_reason,
                    )

                _discard_partial_output(temp_output)
                if selection.mode is EncoderMode.STREAM_COPY:
                    selection = selection_for_cpu(resolved_settings.performance_mode)
                else:
                    selection = self._encoder_strategy.fallback_selection(
                        failed_encoders,
                        resolved_settings.performance_mode,
                    )
                encoder_label = selection.video_encoder
                reporter.checkpoint(ProcessingStage.ENCODING, encoder=encoder_label)

                while True:
                    try:
                        self._video_encoder.encode(
                            media,
                            keep_intervals,
                            temp_output,
                            selection,
                            cancel_token=cancel_token,
                            progress_callback=on_encoding_progress,
                        )
                        break
                    except CancellationError:
                        raise
                    except ProcessingError as retry_exc:
                        if selection.mode is EncoderMode.CPU:
                            raise ProcessingError(
                                str(retry_exc),
                                stage=getattr(retry_exc, "stage", None),
                                selected_encoder=original_encoder_label,
                                failed_encoder=getattr(
                                    retry_exc,
                                    "failed_encoder",
                                    selection.video_encoder,
                                ),
                                final_encoder=selection.video_encoder,
                                fallback_used=True,
                                fallback_reason=fallback_reason,
                                exit_code=getattr(retry_exc, "exit_code", None),
                                command=getattr(retry_exc, "command", None),
                            ) from retry_exc

                        failed_encoders.add(selection.video_encoder)
                        self._ffmpeg.mark_encoder_unusable(
                            selection.video_encoder,
                            str(retry_exc),
                        )
                        _discard_partial_output(temp_output)
                        selection = self._encoder_strategy.fallback_selection(
                            failed_encoders,
                            resolved_settings.performance_mode,
                        )
                        encoder_label = selection.video_encoder
                        reporter.checkpoint(
                            ProcessingStage.ENCODING,
                            encoder=encoder_label,
                        )

            reporter.checkpoint(ProcessingStage.FINALIZING, encoder=encoder_label)
            final_duration = self._probe_duration(temp_output)
            self._video_encoder.move_output(temp_output, output_path)
        except CancellationError:
            workspace.cleanup()
            raise
        finally:
            workspace.cleanup()

        elapsed = time.perf_counter() - started_perf
        removed = max(0.0, media.duration - final_duration)
        reporter.complete()

        return ProcessingResult(
            input_path=str(Path(input_path).resolve()),
            output_path=str(output_path.resolve()),
            original_duration=media.duration,
            final_duration=final_duration,
            removed_duration=removed,
            processing_time=elapsed,
            encoder=encoder_label,
            encoder_fallback_reason=fallback_reason,
            failed_encoder=original_encoder_label if fallback_reason else None,
        )

    def _probe_duration(self, output_path: Path) -> float:
        from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService

        info = FFprobeService().probe(output_path)
        return info.duration


def _discard_partial_output(path: Path) -> None:
    """Remove an incomplete temp output before retrying with another encoder."""
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass
