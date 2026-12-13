from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ParsedProgressLine:
    out_time_seconds: float | None = None
    speed: float | None = None
    progress_status: str | None = None


def parse_progress_chunk(chunk: str) -> ParsedProgressLine:
    out_time_seconds: float | None = None
    speed: float | None = None
    progress_status: str | None = None

    for raw_line in chunk.splitlines():
        line = raw_line.strip()
        if not line or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if key in {"out_time_us", "out_time_ms"}:
            try:
                # FFmpeg reports these fields in microseconds despite the _ms suffix.
                out_time_seconds = int(value) / 1_000_000
            except ValueError:
                continue
        elif key == "speed":
            try:
                speed = float(value.removesuffix("x"))
            except ValueError:
                continue
        elif key == "progress":
            progress_status = value

    return ParsedProgressLine(
        out_time_seconds=out_time_seconds,
        speed=speed,
        progress_status=progress_status,
    )


def percent_from_out_time(out_time_seconds: float | None, duration: float) -> float:
    if out_time_seconds is None or duration <= 0:
        return 0.0
    return min(100.0, max(0.0, (out_time_seconds / duration) * 100.0))
