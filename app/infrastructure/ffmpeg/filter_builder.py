from __future__ import annotations

from app.domain.models.keep_interval import KeepInterval
from app.domain.rules.errors import ValidationError


def build_trim_concat_filter(keep_intervals: list[KeepInterval]) -> str:
    if not keep_intervals:
        msg = "At least one keep interval is required to build a filter"
        raise ValidationError(msg)

    filters: list[str] = []
    concat_inputs: list[str] = []

    for index, interval in enumerate(keep_intervals):
        start = _format_time(interval.start)
        end = _format_time(interval.end)
        video_label = f"v{index}"
        audio_label = f"a{index}"
        filters.append(
            f"[0:v]trim=start={start}:end={end},setpts=PTS-STARTPTS[{video_label}]"
        )
        filters.append(
            f"[0:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[{audio_label}]"
        )
        concat_inputs.extend([f"[{video_label}]", f"[{audio_label}]"])

    segment_count = len(keep_intervals)
    concat_line = "".join(concat_inputs) + f"concat=n={segment_count}:v=1:a=1[outv][outa]"
    filters.append(concat_line)
    return ";".join(filters)


def _format_time(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")
