from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from app.application.jobs.encoder_probe_job import EncoderProbeJob
from app.application.jobs.probe_media_job import ProbeMediaJob
from app.application.jobs.processing_job import ProcessingJob
from app.application.services.config_service import AppConfig, ConfigService
from app.application.services.user_error_messages import user_error_body, user_error_title
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.media_info import MediaInfo
from app.domain.models.processing_result import ProcessingResult
from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService
from app.infrastructure.logging.error_logger import ErrorLogger
from app.infrastructure.windows.sleep_preventer import SleepPreventer


class MainController(QObject):
    config_changed = Signal(object)
    media_loaded = Signal(object)
    media_cleared = Signal()
    probe_failed = Signal(str)
    view_changed = Signal(str)
    progress_updated = Signal(object)
    processing_completed = Signal(object)
    processing_failed = Signal(str, str)
    processing_cancelled = Signal()
    status_message = Signal(str)
    encoder_status_changed = Signal(str)

    VIEW_SETUP = "setup"
    VIEW_PROCESSING = "processing"
    VIEW_RESULT = "result"

    def __init__(
        self,
        *,
        config_service: ConfigService | None = None,
        ffmpeg_service: FFmpegService | None = None,
        error_logger: ErrorLogger | None = None,
        sleep_preventer: SleepPreventer | None = None,
    ) -> None:
        super().__init__()
        self._config_service = config_service or ConfigService()
        self._ffmpeg = ffmpeg_service or FFmpegService()
        self._error_logger = error_logger or ErrorLogger(_default_log_dir())
        self._sleep_preventer = sleep_preventer or SleepPreventer()
        self._config = self._config_service.load()
        self._media: MediaInfo | None = None
        self._input_path: Path | None = None
        self._probe_job: ProbeMediaJob | None = None
        self._encoder_probe_job: EncoderProbeJob | None = None
        self._processing_job: ProcessingJob | None = None
        self._last_result: ProcessingResult | None = None
        self._encoder_description = "Detectando encoder…"

    @property
    def config(self) -> AppConfig:
        return self._config

    @property
    def media(self) -> MediaInfo | None:
        return self._media

    @property
    def input_path(self) -> Path | None:
        return self._input_path

    @property
    def last_result(self) -> ProcessingResult | None:
        return self._last_result

    @property
    def is_processing(self) -> bool:
        return self._processing_job is not None

    def startup(self) -> None:
        self.config_changed.emit(self._config)
        self._emit_status_ready()
        self._start_encoder_probe()

    def available_encoder_description(self) -> str:
        """Return the cached description without spawning FFmpeg."""
        return self._encoder_description

    def _start_encoder_probe(self) -> None:
        if self._encoder_probe_job is not None:
            return
        job = EncoderProbeJob(ffmpeg_service=self._ffmpeg)
        job.completed.connect(self._on_encoder_probe_completed)
        job.failed.connect(self._on_encoder_probe_failed)
        job.finished.connect(self._on_encoder_probe_finished)
        self._encoder_probe_job = job
        job.start()

    def _on_encoder_probe_completed(self, hardware_encoder: object) -> None:
        descriptions = {
            "h264_nvenc": "NVIDIA NVENC disponible (se usará si aplica)",
            "h264_qsv": "Intel Quick Sync disponible (se usará si aplica)",
            "h264_amf": "AMD AMF disponible (se usará si aplica)",
        }
        self._encoder_description = descriptions.get(
            str(hardware_encoder),
            "CPU (libx264)",
        )
        self.encoder_status_changed.emit(self._encoder_description)

    def _on_encoder_probe_failed(self, _message: str) -> None:
        self._encoder_description = (
            "CPU (libx264) — no se pudo comprobar la aceleración por hardware"
        )
        self.encoder_status_changed.emit(self._encoder_description)

    def _on_encoder_probe_finished(self) -> None:
        self._encoder_probe_job = None

    def shutdown(self) -> None:
        """Wait for background probes before the window is destroyed."""
        job = self._encoder_probe_job
        if job is not None and job.isRunning():
            job.wait(3000)

    def select_input(self, path: str | Path) -> None:
        resolved = Path(path)
        if resolved.suffix.lower() != ".mp4":
            self.probe_failed.emit("Solo se admiten archivos .mp4")
            return

        self._cancel_probe()
        self._media = None
        self._input_path = resolved
        self.media_cleared.emit()
        self.status_message.emit("Analizando archivo…")

        self._probe_job = ProbeMediaJob(resolved)
        self._probe_job.completed.connect(self._on_probe_completed)
        self._probe_job.failed.connect(self._on_probe_failed)
        self._probe_job.start()

    def update_config(self, config: AppConfig) -> None:
        self._config = config
        self._config_service.save(config)
        self.config_changed.emit(config)

    def set_preset(self, preset: SilencePreset) -> None:
        self.update_config(
            AppConfig(
                silence_preset=preset,
                performance_mode=self._config.performance_mode,
                silence_threshold_db=self._config.silence_threshold_db,
                minimum_silence_duration=self._config.minimum_silence_duration,
                pre_margin=self._config.pre_margin,
                post_margin=self._config.post_margin,
                output_directory=self._config.output_directory,
                prevent_sleep=self._config.prevent_sleep,
            )
        )

    def set_performance_mode(self, mode: PerformanceMode) -> None:
        self.update_config(
            AppConfig(
                silence_preset=self._config.silence_preset,
                performance_mode=mode,
                silence_threshold_db=self._config.silence_threshold_db,
                minimum_silence_duration=self._config.minimum_silence_duration,
                pre_margin=self._config.pre_margin,
                post_margin=self._config.post_margin,
                output_directory=self._config.output_directory,
                prevent_sleep=self._config.prevent_sleep,
            )
        )

    def set_output_directory(self, directory: str | None) -> None:
        self.update_config(
            AppConfig(
                silence_preset=self._config.silence_preset,
                performance_mode=self._config.performance_mode,
                silence_threshold_db=self._config.silence_threshold_db,
                minimum_silence_duration=self._config.minimum_silence_duration,
                pre_margin=self._config.pre_margin,
                post_margin=self._config.post_margin,
                output_directory=directory,
                prevent_sleep=self._config.prevent_sleep,
            )
        )

    def restore_defaults(self) -> AppConfig:
        config = self._config_service.restore_defaults()
        self._config = config
        self.config_changed.emit(config)
        self._emit_status_ready()
        return config

    def can_process(self) -> bool:
        return self._media is not None and self._processing_job is None

    def start_processing(self) -> None:
        if not self.can_process() or self._input_path is None:
            return

        settings = self._config.to_processing_settings()
        self._processing_job = ProcessingJob(self._input_path, settings)
        self._processing_job.progress.connect(self.progress_updated.emit)
        self._processing_job.completed.connect(self._on_processing_completed)
        self._processing_job.failed.connect(self._on_processing_failed)
        self._processing_job.cancelled.connect(self._on_processing_cancelled)
        self._acquire_sleep_prevention()
        self._processing_job.start()
        self.view_changed.emit(self.VIEW_PROCESSING)
        self.status_message.emit("Procesando…")

    def cancel_processing(self) -> None:
        if self._processing_job is not None:
            self._processing_job.request_cancel()

    def retry_processing(self) -> None:
        self.view_changed.emit(self.VIEW_SETUP)
        self._emit_status_ready()
        self.start_processing()

    def reset_for_new_video(self) -> None:
        self._last_result = None
        self._input_path = None
        self._media = None
        self.media_cleared.emit()
        self.view_changed.emit(self.VIEW_SETUP)
        self._emit_status_ready()

    def log_dir(self) -> Path:
        return self._error_logger.log_dir

    def technical_versions(self) -> tuple[str | None, str | None]:
        return self._safe_ffmpeg_version(), self._safe_ffprobe_version()

    def _on_probe_completed(self, media: object) -> None:
        assert isinstance(media, MediaInfo)
        self._media = media
        self.media_loaded.emit(media)
        self._emit_status_ready()

    def _on_probe_failed(self, message: str) -> None:
        self._input_path = None
        self._media = None
        self.media_cleared.emit()
        self.probe_failed.emit(message)
        self._emit_status_ready()

    def _on_processing_completed(self, result: object) -> None:
        assert isinstance(result, ProcessingResult)
        self._last_result = result
        self._processing_job = None
        self._release_sleep_prevention()
        if result.encoder_fallback_reason is not None:
            self._log_encoder_fallback(result)
        self.processing_completed.emit(result)
        self.view_changed.emit(self.VIEW_RESULT)
        self.status_message.emit("Video completado")

    def _on_processing_failed(self, message: str) -> None:
        error = self._processing_job.last_error if self._processing_job is not None else None
        self._processing_job = None
        self._release_sleep_prevention()
        log_path = self._log_processing_error(message, error)
        body = user_error_body(message)
        if log_path is not None:
            body = f"{body}\n\nLog técnico: {log_path}"
        self.processing_failed.emit(user_error_title(), body)
        self.view_changed.emit(self.VIEW_SETUP)
        self._emit_status_ready()

    def _on_processing_cancelled(self) -> None:
        self._processing_job = None
        self._release_sleep_prevention()
        self.processing_cancelled.emit()
        self.view_changed.emit(self.VIEW_SETUP)
        self._emit_status_ready()

    def _log_processing_error(self, message: str, error: object | None = None) -> Path | None:
        try:
            ffmpeg_version = self._safe_ffmpeg_version()
            ffprobe_version = self._safe_ffprobe_version()
        except Exception:  # noqa: BLE001 — logging must not block UI recovery
            ffmpeg_version = None
            ffprobe_version = None

        try:
            return self._error_logger.log_error(
                message,
                context="processing",
                technical_detail=message,
                ffmpeg_version=ffmpeg_version,
                ffprobe_version=ffprobe_version,
                encoder=getattr(error, "final_encoder", None),
                command=getattr(error, "command", None),
                config_snapshot=self._config.to_dict(),
                stage=getattr(error, "stage", None),
                selected_encoder=getattr(error, "selected_encoder", None),
                failed_encoder=getattr(error, "failed_encoder", None),
                final_encoder=getattr(error, "final_encoder", None),
                fallback_used=bool(getattr(error, "fallback_used", False)),
                fallback_reason=getattr(error, "fallback_reason", None),
                exit_code=getattr(error, "exit_code", None),
            )
        except Exception:  # noqa: BLE001 — logging must not block UI recovery
            return None

    def _log_encoder_fallback(self, result: ProcessingResult) -> None:
        failed_encoder = result.failed_encoder or "hardware encoder"
        try:
            self._error_logger.log_event(
                f"{failed_encoder} falló durante la codificación; se usó {result.encoder}",
                level="warning",
                context="processing",
                technical_detail=result.encoder_fallback_reason or "",
                ffmpeg_version=self._safe_ffmpeg_version(),
                ffprobe_version=self._safe_ffprobe_version(),
                encoder=result.encoder,
                selected_encoder=failed_encoder,
                failed_encoder=failed_encoder,
                final_encoder=result.encoder,
                fallback_used=True,
                fallback_reason=result.encoder_fallback_reason,
                stage="encoding",
            )
        except Exception:  # noqa: BLE001 — logging must not block UI recovery
            pass

    def _safe_ffmpeg_version(self) -> str | None:
        try:
            from app.infrastructure.ffmpeg.binary_paths import resolve_ffmpeg_path
            from app.infrastructure.ffmpeg.subprocess_runner import SubprocessRunner

            result = SubprocessRunner().run(
                [str(resolve_ffmpeg_path()), "-version"],
                timeout=10.0,
            )
            if result.returncode != 0:
                return None
            lines = result.stdout.splitlines()
            return lines[0] if lines else None
        except Exception:  # noqa: BLE001 — version probe is best-effort for logs
            return None

    def _safe_ffprobe_version(self) -> str | None:
        try:
            from app.infrastructure.ffmpeg.ffprobe_service import FFprobeService

            return FFprobeService().version()
        except Exception:  # noqa: BLE001 — version probe is best-effort for logs
            return None

    def _emit_status_ready(self) -> None:
        if self._media is not None:
            self.status_message.emit("● Listo para procesar")
        else:
            self.status_message.emit("● Selecciona un video .mp4")

    def _cancel_probe(self) -> None:
        if self._probe_job is not None and self._probe_job.isRunning():
            self._probe_job.wait(2000)
        self._probe_job = None

    def _acquire_sleep_prevention(self) -> None:
        if self._config.prevent_sleep:
            self._sleep_preventer.acquire()

    def _release_sleep_prevention(self) -> None:
        self._sleep_preventer.release()


def _default_log_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "SilentCut" / "logs"
    return Path.home() / ".silentcut" / "logs"
