from __future__ import annotations

import subprocess
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from app.domain.models.processing_progress import ProcessingProgress
from app.domain.rules.errors import CancellationError, ProcessingError
from app.infrastructure.ffmpeg.binary_paths import resolve_ffmpeg_path
from app.infrastructure.ffmpeg.cancellation import CancellationToken
from app.infrastructure.ffmpeg.progress_parser import (
    parse_progress_chunk,
    percent_from_out_time,
)
from app.infrastructure.ffmpeg.subprocess_runner import ProcessResult, SubprocessRunner

ProgressCallback = Callable[[ProcessingProgress], None]

_ENCODER_PROBE_TIMEOUT_SECONDS = 8.0
_ENCODER_LIST_TIMEOUT_SECONDS = 10.0
_ENCODER_LIST_CACHE: dict[str, frozenset[str]] = {}
_ENCODER_PROBE_CACHE: dict[tuple[str, str], bool] = {}
_ENCODER_PROBE_DETAIL: dict[tuple[str, str], str] = {}
_ENCODER_PROBE_LOCKS: dict[tuple[str, str], threading.Lock] = {}
_ENCODER_CACHE_LOCK = threading.Lock()

_PROBE_SOURCE_ARGS: tuple[str, ...] = (
    "-f",
    "lavfi",
    "-i",
    "color=c=black:s=256x256:r=30:d=0.1",
    "-frames:v",
    "1",
    "-pix_fmt",
    "yuv420p",
)


class FFmpegService:
    def __init__(
        self,
        runner: SubprocessRunner | None = None,
        ffmpeg_path: Path | None = None,
    ) -> None:
        self._runner = runner or SubprocessRunner()
        self._ffmpeg_path = ffmpeg_path

    def run(
        self,
        args: Sequence[str],
        *,
        timeout: float | None = None,
        cancel_token: CancellationToken | None = None,
    ) -> ProcessResult:
        ffmpeg = self._ffmpeg_path or resolve_ffmpeg_path()
        command = [str(ffmpeg), *args]
        return self._runner.run(command, timeout=timeout, cancel_token=cancel_token)

    def run_with_progress(
        self,
        args: Sequence[str],
        *,
        stage: str,
        duration: float,
        progress_callback: ProgressCallback | None = None,
        cancel_token: CancellationToken | None = None,
        encoder: str | None = None,
        timeout: float | None = None,
    ) -> ProcessResult:
        ffmpeg = self._ffmpeg_path or resolve_ffmpeg_path()
        command = [
            str(ffmpeg),
            "-progress",
            "pipe:1",
            "-nostats",
            *args,
        ]
        started = time.monotonic()
        buffer = ""

        def on_line(line: str) -> None:
            nonlocal buffer
            if cancel_token and cancel_token.is_cancelled():
                return
            buffer += line
            if not line.strip():
                _emit_progress(
                    buffer,
                    stage=stage,
                    duration=duration,
                    started=started,
                    progress_callback=progress_callback,
                    encoder=encoder,
                )
                buffer = ""

        result = self._runner.run(
            command,
            timeout=timeout,
            cancel_token=cancel_token,
            on_stdout_line=on_line,
        )
        if buffer.strip():
            _emit_progress(
                buffer,
                stage=stage,
                duration=duration,
                started=started,
                progress_callback=progress_callback,
                encoder=encoder,
            )
        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled")
        return result

    def describe_command(self, args: Sequence[str]) -> str:
        """Build a readable command string for logs, with no environment data."""
        try:
            ffmpeg = self._ffmpeg_path or resolve_ffmpeg_path()
        except (FileNotFoundError, OSError):
            return subprocess.list2cmdline(list(args))
        return subprocess.list2cmdline([str(ffmpeg), *args])

    def version(self) -> str:
        result = self.run(["-version"], timeout=30.0)
        if result.returncode != 0:
            msg = "Could not read FFmpeg version"
            raise ProcessingError(msg)
        first_line = result.stdout.splitlines()
        return first_line[0] if first_line else "unknown"

    def available_encoders(self) -> set[str]:
        ffmpeg = self._ffmpeg_path or resolve_ffmpeg_path()
        key = str(ffmpeg.resolve())
        with _ENCODER_CACHE_LOCK:
            cached = _ENCODER_LIST_CACHE.get(key)
        if cached is not None:
            return set(cached)

        result = self.run(
            ["-hide_banner", "-encoders"],
            timeout=_ENCODER_LIST_TIMEOUT_SECONDS,
        )
        if result.returncode != 0:
            msg = "Could not list FFmpeg encoders"
            raise ProcessingError(msg)

        encoders: set[str] = set()
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0].strip().startswith("V"):
                encoders.add(parts[1].strip())

        with _ENCODER_CACHE_LOCK:
            _ENCODER_LIST_CACHE[key] = frozenset(encoders)
        return encoders

    def has_encoder(self, encoder_name: str) -> bool:
        """Return True only when FFmpeg was compiled with the encoder."""
        return encoder_name in self.available_encoders()

    def has_operational_encoder(self, encoder_name: str) -> bool:
        """Return True only when the encoder is compiled AND initializes at runtime.

        Compiling an encoder (for example ``h264_nvenc``) does not imply the
        hardware or driver can use it. This probe performs a minimal encode so
        such failures fall back to CPU instead of aborting the job.
        """
        try:
            if not self.has_encoder(encoder_name):
                return False
        except (ProcessingError, FileNotFoundError, OSError, TimeoutError):
            return False
        return self.probe_encoder_operational(encoder_name)

    def probe_encoder_operational(self, encoder_name: str, *, force: bool = False) -> bool:
        try:
            ffmpeg = self._ffmpeg_path or resolve_ffmpeg_path()
        except (FileNotFoundError, OSError) as exc:
            self._store_probe_result(("<unresolved>", encoder_name), False, str(exc))
            return False

        key = (str(ffmpeg.resolve()), encoder_name)
        if not force:
            with _ENCODER_CACHE_LOCK:
                cached = _ENCODER_PROBE_CACHE.get(key)
            if cached is not None:
                return cached

        with _ENCODER_CACHE_LOCK:
            probe_lock = _ENCODER_PROBE_LOCKS.get(key)
            if probe_lock is None:
                probe_lock = threading.Lock()
                _ENCODER_PROBE_LOCKS[key] = probe_lock

        with probe_lock:
            with _ENCODER_CACHE_LOCK:
                cached = _ENCODER_PROBE_CACHE.get(key)
            if cached is not None and not force:
                return cached

            operational, detail = self._run_encoder_probe(ffmpeg, encoder_name)
            self._store_probe_result(key, operational, detail)
            return operational

    def mark_encoder_unusable(self, encoder_name: str, detail: str) -> None:
        """Remember a runtime encoder failure so later jobs skip it."""
        try:
            ffmpeg = self._ffmpeg_path or resolve_ffmpeg_path()
        except (FileNotFoundError, OSError):
            return
        self._store_probe_result((str(ffmpeg.resolve()), encoder_name), False, detail)

    def encoder_probe_detail(self, encoder_name: str) -> str | None:
        """Return the last probe failure detail for logging, if any."""
        try:
            ffmpeg = self._ffmpeg_path or resolve_ffmpeg_path()
        except (FileNotFoundError, OSError):
            return None
        key = (str(ffmpeg.resolve()), encoder_name)
        with _ENCODER_CACHE_LOCK:
            return _ENCODER_PROBE_DETAIL.get(key)

    def _run_encoder_probe(self, ffmpeg: Path, encoder_name: str) -> tuple[bool, str]:
        command = [
            str(ffmpeg),
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            *_PROBE_SOURCE_ARGS,
            "-c:v",
            encoder_name,
            "-f",
            "null",
            "-",
        ]
        try:
            result = self._runner.run(command, timeout=_ENCODER_PROBE_TIMEOUT_SECONDS)
        except TimeoutError:
            return False, f"encoder probe timed out after {_ENCODER_PROBE_TIMEOUT_SECONDS}s"
        except (FileNotFoundError, OSError) as exc:
            return False, f"encoder probe could not start: {exc}"
        except Exception as exc:  # noqa: BLE001 — probe must never crash the caller
            return False, f"encoder probe failed: {exc}"

        if result.returncode == 0:
            return True, ""
        detail = _probe_error_line(result.stderr)
        return False, detail or f"encoder probe exit code {result.returncode}"

    @staticmethod
    def _store_probe_result(key: tuple[str, str], operational: bool, detail: str) -> None:
        with _ENCODER_CACHE_LOCK:
            _ENCODER_PROBE_CACHE[key] = operational
            if operational:
                _ENCODER_PROBE_DETAIL.pop(key, None)
            else:
                _ENCODER_PROBE_DETAIL[key] = detail


def clear_encoder_caches() -> None:
    """Drop cached encoder lists and probe results (tests and config changes)."""
    with _ENCODER_CACHE_LOCK:
        _ENCODER_LIST_CACHE.clear()
        _ENCODER_PROBE_CACHE.clear()
        _ENCODER_PROBE_DETAIL.clear()
        _ENCODER_PROBE_LOCKS.clear()


_PROBE_ERROR_MARKERS = (
    "amfrt",
    "failed to open",
    "failed to create",
    "cannot load",
    "no capable devices",
    "unknown encoder",
    "error while opening encoder",
    "not found",
    "driver",
)


def _probe_error_line(stderr: str) -> str:
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    for marker in _PROBE_ERROR_MARKERS:
        for line in lines:
            if marker in line.lower():
                return line
    return lines[-1] if lines else ""


def _emit_progress(
    chunk: str,
    *,
    stage: str,
    duration: float,
    started: float,
    progress_callback: ProgressCallback | None,
    encoder: str | None,
) -> None:
    if progress_callback is None:
        return
    parsed = parse_progress_chunk(chunk)
    percent = percent_from_out_time(parsed.out_time_seconds, duration)
    progress_callback(
        ProcessingProgress(
            stage=stage,
            percent=percent,
            elapsed=time.monotonic() - started,
            speed=parsed.speed,
            encoder=encoder,
        )
    )
