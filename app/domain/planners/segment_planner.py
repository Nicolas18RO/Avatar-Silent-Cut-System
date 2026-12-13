from __future__ import annotations

from app.domain.models.keep_interval import KeepInterval
from app.domain.models.silence_interval import SilenceInterval
from app.domain.rules.errors import ValidationError


class SegmentPlanner:
    """Convert detected silences into keep intervals with user margins."""

    def plan(
        self,
        duration: float,
        silences: list[SilenceInterval],
        *,
        pre_margin: float,
        post_margin: float,
    ) -> list[KeepInterval]:
        if duration <= 0:
            msg = "Duration must be positive to plan segments"
            raise ValidationError(msg)
        if pre_margin < 0 or post_margin < 0:
            msg = "Margins must be non-negative"
            raise ValidationError(msg)

        removals = self._build_removals(silences, pre_margin, post_margin, duration)
        if not removals:
            return [KeepInterval(start=0.0, end=duration)]

        return self._removals_to_keep(duration, removals)

    def _build_removals(
        self,
        silences: list[SilenceInterval],
        pre_margin: float,
        post_margin: float,
        duration: float,
    ) -> list[tuple[float, float]]:
        adjusted: list[tuple[float, float]] = []
        for silence in silences:
            start = silence.start + pre_margin
            end = silence.end - post_margin
            if end <= start:
                continue
            clamped = self._clamp_interval(start, end, duration)
            if clamped is not None:
                adjusted.append(clamped)

        return self._merge_intervals(adjusted)

    def _removals_to_keep(
        self,
        duration: float,
        removals: list[tuple[float, float]],
    ) -> list[KeepInterval]:
        keep: list[KeepInterval] = []
        cursor = 0.0

        for remove_start, remove_end in removals:
            if remove_start > cursor:
                keep.append(KeepInterval(start=cursor, end=remove_start))
            cursor = max(cursor, remove_end)

        if cursor < duration:
            keep.append(KeepInterval(start=cursor, end=duration))

        return keep

    @staticmethod
    def _clamp_interval(start: float, end: float, duration: float) -> tuple[float, float] | None:
        clamped_start = max(0.0, min(start, duration))
        clamped_end = max(0.0, min(end, duration))
        if clamped_end <= clamped_start:
            return None
        return clamped_start, clamped_end

    @staticmethod
    def _merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
        if not intervals:
            return []

        sorted_intervals = sorted(intervals, key=lambda item: item[0])
        merged: list[tuple[float, float]] = [sorted_intervals[0]]

        for start, end in sorted_intervals[1:]:
            last_start, last_end = merged[-1]
            if start <= last_end:
                merged[-1] = (last_start, max(last_end, end))
            else:
                merged.append((start, end))

        return merged
