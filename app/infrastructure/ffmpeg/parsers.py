from __future__ import annotations

import json
import re
from fractions import Fraction
from typing import Any

from app.domain.models.media_info import MediaInfo
from app.domain.rules.errors import ProcessingError


def parse_ffprobe_json(payload: str, source_path: str) -> MediaInfo:
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as exc:
        msg = "FFprobe returned invalid JSON"
        raise ProcessingError(msg) from exc

    if not isinstance(data, dict):
        msg = "FFprobe JSON root must be an object"
        raise ProcessingError(msg)

    streams = data.get("streams")
    if not isinstance(streams, list):
        msg = "FFprobe JSON missing streams"
        raise ProcessingError(msg)

    video_stream = _first_stream(streams, "video")
    if video_stream is None:
        msg = "Video stream not found"
        raise ProcessingError(msg)

    audio_stream = _first_stream(streams, "audio")
    format_block = data.get("format")
    duration = _parse_duration(format_block, video_stream)

    width = _require_int(video_stream.get("width"), "width")
    height = _require_int(video_stream.get("height"), "height")
    fps = _parse_fps(video_stream)
    video_codec = str(video_stream.get("codec_name") or "unknown")
    audio_codec = None if audio_stream is None else str(audio_stream.get("codec_name") or "unknown")

    return MediaInfo(
        path=source_path,
        duration=duration,
        width=width,
        height=height,
        fps=fps,
        video_codec=video_codec,
        audio_codec=audio_codec,
        has_audio=audio_stream is not None,
    )


def _first_stream(streams: list[Any], codec_type: str) -> dict[str, Any] | None:
    for stream in streams:
        if isinstance(stream, dict) and stream.get("codec_type") == codec_type:
            return stream
    return None


def _parse_duration(format_block: Any, video_stream: dict[str, Any]) -> float:
    candidates: list[Any] = []
    if isinstance(format_block, dict):
        candidates.append(format_block.get("duration"))
    candidates.append(video_stream.get("duration"))

    for candidate in candidates:
        if candidate is None:
            continue
        try:
            value = float(candidate)
        except (TypeError, ValueError):
            continue
        if value > 0:
            return value

    msg = "Could not determine media duration"
    raise ProcessingError(msg)


def _parse_fps(video_stream: dict[str, Any]) -> float:
    for key in ("avg_frame_rate", "r_frame_rate"):
        raw = video_stream.get(key)
        if not raw or raw in {"0/0", "N/A"}:
            continue
        try:
            fps = float(Fraction(str(raw)))
        except (ValueError, ZeroDivisionError):
            continue
        if fps > 0:
            return fps

    msg = "Could not determine video frame rate"
    raise ProcessingError(msg)


def _require_int(value: Any, field: str) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    msg = f"FFprobe missing valid {field}"
    raise ProcessingError(msg)


_SILENCE_START_RE = re.compile(r"silence_start:\s*([0-9.+-eE]+)")
_SILENCE_END_RE = re.compile(r"silence_end:\s*([0-9.+-eE]+)")


def parse_silencedetect_output(stderr: str) -> list[tuple[float, float]]:
    """Parse FFmpeg silencedetect log lines into (start, end) pairs."""
    starts = [float(match.group(1)) for match in _SILENCE_START_RE.finditer(stderr)]
    ends = [float(match.group(1)) for match in _SILENCE_END_RE.finditer(stderr)]

    pairs: list[tuple[float, float]] = []
    end_index = 0
    for start in starts:
        while end_index < len(ends) and ends[end_index] < start:
            end_index += 1
        if end_index >= len(ends):
            break
        end = ends[end_index]
        end_index += 1
        if end >= start:
            pairs.append((start, end))

    return pairs
