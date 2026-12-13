from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    input_path: str
    strategy: str
    encoder: str
    analysis_time: float
    processing_time: float
    total_time: float
    original_duration: float
    final_duration: float
    removed_duration: float
    output_size: int
    output_path: str
    width: int
    height: int
    fps: float
    audio_sync_ok: bool
    silence_count: int
    keep_segment_count: int
    skipped: bool = False
    skip_reason: str | None = None
    video_quality_note: str = "manual review recommended"
    cpu_usage_percent: float | None = None
    gpu_usage_percent: float | None = None
    parameters: dict[str, str | float | int] | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
