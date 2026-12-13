from __future__ import annotations

import subprocess
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from app.domain.rules.errors import CancellationError
from app.infrastructure.ffmpeg.cancellation import CancellationToken
from app.infrastructure.ffmpeg.subprocess_flags import subprocess_creationflags

LineCallback = Callable[[str], None]
_PROCESS_KILL_GRACE_SECONDS = 3.0


@dataclass(frozen=True, slots=True)
class ProcessResult:
    returncode: int
    stdout: str
    stderr: str


class SubprocessRunner:
    def run(
        self,
        command: Sequence[str],
        *,
        timeout: float | None = None,
        cancel_token: CancellationToken | None = None,
        on_stdout_line: LineCallback | None = None,
    ) -> ProcessResult:
        if on_stdout_line is None and (cancel_token is None or not cancel_token.is_cancelled()):
            return self._run_blocking(command, timeout=timeout, cancel_token=cancel_token)
        return self._run_with_streaming(
            command,
            timeout=timeout,
            cancel_token=cancel_token,
            on_stdout_line=on_stdout_line,
        )

    def _run_blocking(
        self,
        command: Sequence[str],
        *,
        timeout: float | None,
        cancel_token: CancellationToken | None,
    ) -> ProcessResult:
        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled before subprocess start")

        completed = subprocess.run(
            list(command),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            creationflags=subprocess_creationflags(),
        )
        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled")
        return ProcessResult(
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )

    def _run_with_streaming(
        self,
        command: Sequence[str],
        *,
        timeout: float | None,
        cancel_token: CancellationToken | None,
        on_stdout_line: LineCallback | None,
    ) -> ProcessResult:
        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled before subprocess start")

        process = subprocess.Popen(
            list(command),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess_creationflags(),
        )
        stderr_chunks: list[str] = []

        def _drain_stderr() -> None:
            if process.stderr is None:
                return
            stderr_chunks.append(process.stderr.read())

        stderr_thread = threading.Thread(target=_drain_stderr, daemon=True)
        stderr_thread.start()

        started = time.monotonic()
        stdout_lines: list[str] = []

        try:
            while True:
                if cancel_token and cancel_token.is_cancelled():
                    self._terminate_process(process)
                    raise CancellationError("Processing cancelled")

                if timeout is not None and time.monotonic() - started > timeout:
                    self._terminate_process(process)
                    msg = f"Subprocess timed out after {timeout} seconds"
                    raise TimeoutError(msg)

                if process.stdout is None:
                    break

                line = process.stdout.readline()
                if line:
                    stdout_lines.append(line)
                    if on_stdout_line:
                        on_stdout_line(line)
                    continue

                if process.poll() is not None:
                    break

            return_code = process.wait(timeout=_PROCESS_KILL_GRACE_SECONDS)
        finally:
            if process.poll() is None:
                self._terminate_process(process)
            stderr_thread.join(timeout=_PROCESS_KILL_GRACE_SECONDS)

        if cancel_token and cancel_token.is_cancelled():
            raise CancellationError("Processing cancelled")

        return ProcessResult(
            returncode=return_code,
            stdout="".join(stdout_lines),
            stderr="".join(stderr_chunks),
        )

    @staticmethod
    def _terminate_process(process: subprocess.Popen[str]) -> None:
        process.terminate()
        try:
            process.wait(timeout=_PROCESS_KILL_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=_PROCESS_KILL_GRACE_SECONDS)
