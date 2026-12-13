from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from app.application.services.benchmark_report import BenchmarkReportWriter
from app.application.services.encoder_strategy import EncoderStrategy
from app.application.services.media_validator import MediaValidator
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.models.benchmark_result import BenchmarkResult
from app.domain.models.encoder_selection import EncoderSelection
from app.domain.models.keep_interval import KeepInterval
from app.domain.models.media_info import MediaInfo
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.planners.segment_planner import SegmentPlanner
from app.domain.rules.encoding_params import (
    selection_for_amf,
    selection_for_cpu,
    selection_for_nvenc,
    selection_for_qsv,
    selection_for_stream_copy,
)
from app.domain.rules.errors import CancellationError
from app.domain.rules.presets import resolve_detection_settings
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService
from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService
from app.infrastructure.ffmpeg.silence_detector import SilenceDetector
from app.infrastructure.ffmpeg.subprocess_runner import SubprocessRunner
from app.infrastructure.ffmpeg.video_encoder import VideoEncoder

STRATEGY_STREAM_COPY = "stream_copy"
STRATEGY_NVENC = "nvenc"
STRATEGY_QSV = "qsv"
STRATEGY_AMF = "amf"
STRATEGY_CPU = "cpu"


class BenchmarkRunner:
    def __init__(
        self,
        *,
        ffmpeg_service: FFmpegService | None = None,
        performance_mode: PerformanceMode = PerformanceMode.BALANCED,
        nvenc_cq: int = 23,
        qsv_quality: int = 23,
        amf_qp: int = 23,
        cpu_crf: int = 23,
    ) -> None:
        self._runner = SubprocessRunner()
        self._ffmpeg = ffmpeg_service or FFmpegService(self._runner)
        self._ffprobe = FFprobeService(self._runner)
        self._validator = MediaValidator(self._ffprobe)
        self._silence_detector = SilenceDetector(self._ffmpeg)
        self._segment_planner = SegmentPlanner()
        self._video_encoder = VideoEncoder(self._ffmpeg)
        self._performance_mode = performance_mode
        self._nvenc_cq = nvenc_cq
        self._qsv_quality = qsv_quality
        self._amf_qp = amf_qp
        self._cpu_crf = cpu_crf

    def run_videos(
        self,
        input_paths: list[Path],
        *,
        output_dir: Path,
        settings: ProcessingSettings,
    ) -> list[BenchmarkResult]:
        results: list[BenchmarkResult] = []
        workspace_root = output_dir / "artifacts"
        workspace_root.mkdir(parents=True, exist_ok=True)

        resolved_settings = resolve_detection_settings(settings)

        for input_path in input_paths:
            analysis = self._analyze(input_path, resolved_settings)
            for strategy in (
                STRATEGY_STREAM_COPY,
                STRATEGY_NVENC,
                STRATEGY_QSV,
                STRATEGY_AMF,
                STRATEGY_CPU,
            ):
                selection, skip_reason = self._selection_for_strategy(
                    strategy,
                    analysis.keep_intervals,
                    analysis.duration,
                )
                if selection is None:
                    results.append(
                        self._skipped_result(
                            input_path,
                            strategy,
                            analysis,
                            reason=skip_reason or self._skip_reason(strategy),
                        )
                    )
                    continue

                try:
                    results.append(
                        self._run_strategy(
                            input_path=input_path,
                            strategy=strategy,
                            selection=selection,
                            analysis=analysis,
                            keep_intervals=analysis.keep_intervals,
                            workspace_root=workspace_root,
                        )
                    )
                except CancellationError:
                    raise
                except Exception as exc:  # noqa: BLE001 — hardware failure must not abort CPU runs
                    if strategy not in (
                        STRATEGY_NVENC,
                        STRATEGY_QSV,
                        STRATEGY_AMF,
                    ):
                        raise
                    results.append(
                        self._skipped_result(
                            input_path,
                            strategy,
                            analysis,
                            reason=f"{selection.video_encoder} runtime failure: {exc}",
                        )
                    )

        return results

    def run_and_write(
        self,
        input_paths: list[Path],
        *,
        output_dir: Path,
        settings: ProcessingSettings,
    ) -> tuple[list[BenchmarkResult], Path, Path]:
        results = self.run_videos(input_paths, output_dir=output_dir, settings=settings)
        writer = BenchmarkReportWriter(output_dir)
        results_path, summary_path = writer.write(results)
        return results, results_path, summary_path

    def _analyze(self, input_path: Path, settings: ProcessingSettings) -> _AnalysisSnapshot:
        started = time.perf_counter()
        media = self._validator.validate_and_probe(input_path)
        silences = self._silence_detector.detect(media, settings)
        keep_intervals = self._segment_planner.plan(
            media.duration,
            silences,
            pre_margin=settings.pre_margin,
            post_margin=settings.post_margin,
        )
        analysis_time = time.perf_counter() - started
        return _AnalysisSnapshot(
            media=media,
            keep_intervals=keep_intervals,
            silences_count=len(silences),
            analysis_time=analysis_time,
            duration=media.duration,
        )

    def _run_strategy(
        self,
        *,
        input_path: Path,
        strategy: str,
        selection: EncoderSelection,
        analysis: _AnalysisSnapshot,
        keep_intervals: list[KeepInterval],
        workspace_root: Path,
    ) -> BenchmarkResult:
        media = analysis.media
        artifact_dir = workspace_root / f"{input_path.stem}_{strategy}"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        output_path = artifact_dir / f"{input_path.stem}_{strategy}.mp4"
        output_path.unlink(missing_ok=True)
        total_started = time.perf_counter()

        encode_started = time.perf_counter()
        encoder_label = self._video_encoder.encode(
            media,
            keep_intervals,
            output_path,
            selection,
        )
        processing_time = time.perf_counter() - encode_started
        probed = self._ffprobe.probe(output_path)
        total_time = time.perf_counter() - total_started
        output_size = output_path.stat().st_size if output_path.exists() else 0

        return BenchmarkResult(
            input_path=str(input_path.resolve()),
            strategy=strategy,
            encoder=encoder_label,
            analysis_time=analysis.analysis_time,
            processing_time=processing_time,
            total_time=total_time,
            original_duration=media.duration,
            final_duration=probed.duration,
            removed_duration=max(0.0, media.duration - probed.duration),
            output_size=output_size,
            output_path=str(output_path.resolve()),
            width=probed.width,
            height=probed.height,
            fps=probed.fps,
            audio_sync_ok=_audio_sync_ok(probed.duration, media.duration),
            silence_count=analysis.silences_count,
            keep_segment_count=len(keep_intervals),
            parameters=_selection_parameters(selection),
        )

    def _selection_for_strategy(
        self,
        strategy: str,
        keep_intervals: list[KeepInterval],
        duration: float,
    ) -> tuple[EncoderSelection | None, str | None]:
        if strategy == STRATEGY_STREAM_COPY:
            if not EncoderStrategy.can_stream_copy_full_file(keep_intervals, duration):
                return None, self._skip_reason(strategy)
            return selection_for_stream_copy(), None

        if strategy == STRATEGY_NVENC:
            if not self._ffmpeg.has_operational_encoder("h264_nvenc"):
                detail = self._ffmpeg.encoder_probe_detail("h264_nvenc")
                reason = "h264_nvenc not operational"
                if detail:
                    reason = f"{reason}: {detail}"
                return None, reason
            return (
                _with_nvenc_cq(selection_for_nvenc(self._performance_mode), self._nvenc_cq),
                None,
            )

        if strategy == STRATEGY_QSV:
            if not self._ffmpeg.has_operational_encoder("h264_qsv"):
                detail = self._ffmpeg.encoder_probe_detail("h264_qsv")
                reason = "h264_qsv not operational"
                if detail:
                    reason = f"{reason}: {detail}"
                return None, reason
            return (
                _with_qsv_quality(
                    selection_for_qsv(self._performance_mode),
                    self._qsv_quality,
                ),
                None,
            )

        if strategy == STRATEGY_AMF:
            if not self._ffmpeg.has_operational_encoder("h264_amf"):
                detail = self._ffmpeg.encoder_probe_detail("h264_amf")
                reason = "h264_amf not operational"
                if detail:
                    reason = f"{reason}: {detail}"
                return None, reason
            return (
                _with_amf_qp(
                    selection_for_amf(self._performance_mode),
                    self._amf_qp,
                ),
                None,
            )

        if strategy == STRATEGY_CPU:
            return _with_cpu_crf(selection_for_cpu(self._performance_mode), self._cpu_crf), None

        return None, self._skip_reason(strategy)

    @staticmethod
    def _skip_reason(strategy: str) -> str:
        if strategy == STRATEGY_STREAM_COPY:
            return "stream copy only valid when no silence is removed"
        if strategy == STRATEGY_NVENC:
            return "h264_nvenc not available in FFmpeg"
        if strategy == STRATEGY_QSV:
            return "h264_qsv not available in FFmpeg"
        if strategy == STRATEGY_AMF:
            return "h264_amf not available in FFmpeg"
        return "unknown strategy"

    @staticmethod
    def _skipped_result(
        input_path: Path,
        strategy: str,
        analysis: _AnalysisSnapshot,
        *,
        reason: str,
    ) -> BenchmarkResult:
        media = analysis.media
        return BenchmarkResult(
            input_path=str(input_path.resolve()),
            strategy=strategy,
            encoder="n/a",
            analysis_time=analysis.analysis_time,
            processing_time=0.0,
            total_time=analysis.analysis_time,
            original_duration=media.duration,
            final_duration=media.duration,
            removed_duration=0.0,
            output_size=0,
            output_path="",
            width=media.width,
            height=media.height,
            fps=media.fps,
            audio_sync_ok=True,
            silence_count=analysis.silences_count,
            keep_segment_count=len(analysis.keep_intervals),
            skipped=True,
            skip_reason=reason,
        )


@dataclass(slots=True)
class _AnalysisSnapshot:
    media: MediaInfo
    keep_intervals: list[KeepInterval]
    silences_count: int
    analysis_time: float
    duration: float


def _replace_video_arg(selection: EncoderSelection, flag: str, value: int) -> EncoderSelection:
    video_args: list[str] = []
    skip_next = False
    for arg in selection.video_args:
        if skip_next:
            video_args.append(str(value))
            skip_next = False
            continue
        video_args.append(arg)
        if arg == flag:
            skip_next = True
    return EncoderSelection(
        mode=selection.mode,
        video_encoder=selection.video_encoder,
        video_args=tuple(video_args),
        audio_encoder=selection.audio_encoder,
        audio_args=selection.audio_args,
    )


def _with_nvenc_cq(selection: EncoderSelection, cq: int) -> EncoderSelection:
    return _replace_video_arg(selection, "-cq", cq)


def _with_amf_qp(selection: EncoderSelection, qp: int) -> EncoderSelection:
    updated = selection
    for option in ("-qp_i", "-qp_p", "-qp_b"):
        updated = _replace_video_arg(updated, option, qp)
    return updated


def _with_qsv_quality(selection: EncoderSelection, quality: int) -> EncoderSelection:
    return _replace_video_arg(selection, "-global_quality", quality)


def _with_cpu_crf(selection: EncoderSelection, crf: int) -> EncoderSelection:
    return _replace_video_arg(selection, "-crf", crf)


def _selection_parameters(selection: EncoderSelection) -> dict[str, str | float | int]:
    params: dict[str, str | float | int] = {
        "mode": selection.mode.value,
        "video_encoder": selection.video_encoder,
        "audio_encoder": selection.audio_encoder,
    }
    args = list(selection.video_args)
    for index, arg in enumerate(args):
        if arg in {"-cq", "-crf", "-preset"} and index + 1 < len(args):
            params[arg.removeprefix("-")] = args[index + 1]
    return params


def _audio_sync_ok(output_duration: float, original_duration: float) -> bool:
    if original_duration <= 0:
        return True
    return 0 <= output_duration <= original_duration + 0.25
