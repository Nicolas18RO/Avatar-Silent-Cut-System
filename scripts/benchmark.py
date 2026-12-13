#!/usr/bin/env python3
"""Run SilentCut encoder/preset benchmarks and write structured reports."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.application.services.benchmark_runner import BenchmarkRunner
from app.application.services.config_service import ConfigService
from app.domain.enums.performance_mode import PerformanceMode
from app.infrastructure.ffmpeg.binary_paths import resolve_ffmpeg_path


def _collect_inputs(input_path: Path | None, input_dir: Path | None) -> list[Path]:
    paths: list[Path] = []
    if input_path is not None:
        paths.append(input_path)
    if input_dir is not None:
        paths.extend(sorted(input_dir.glob("*.mp4")))
    unique: list[Path] = []
    seen: set[str] = set()
    for path in paths:
        key = str(path.resolve())
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _generate_sample_video(target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(resolve_ffmpeg_path()),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "testsrc=duration=5:size=640x360:rate=30",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:duration=5",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        str(target),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        msg = completed.stderr.strip() or "failed to generate sample video"
        raise RuntimeError(msg)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Run SilentCut benchmarks (Tech Design §38–39)")
    parser.add_argument("--input", type=Path, help="Single .mp4 input file")
    parser.add_argument("--input-dir", type=Path, help="Directory containing .mp4 files")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "benchmark",
        help="Directory for results.json, summary.csv, and reports/",
    )
    parser.add_argument("--generate-sample", action="store_true", help="Generate a synthetic sample .mp4")
    parser.add_argument("--nvenc-cq", type=int, default=23)
    parser.add_argument("--qsv-quality", type=int, default=23)
    parser.add_argument("--amf-qp", type=int, default=23)
    parser.add_argument("--cpu-crf", type=int, default=23)
    parser.add_argument(
        "--performance-mode",
        choices=[mode.value for mode in PerformanceMode],
        default=PerformanceMode.BALANCED.value,
    )
    args = parser.parse_args()

    inputs = _collect_inputs(args.input, args.input_dir)
    if args.generate_sample or not inputs:
        sample_path = args.output_dir / "samples" / "benchmark_sample.mp4"
        print(f"Generating sample video: {sample_path}")
        inputs = [_generate_sample_video(sample_path)]

    if not inputs:
        print("No input videos found. Use --input, --input-dir, or --generate-sample.", file=sys.stderr)
        return 1

    missing = [path for path in inputs if not path.exists()]
    if missing:
        for path in missing:
            print(f"Input not found: {path}", file=sys.stderr)
        return 1

    config = ConfigService().load_defaults()
    settings = config.to_processing_settings()
    runner = BenchmarkRunner(
        performance_mode=PerformanceMode(args.performance_mode),
        nvenc_cq=args.nvenc_cq,
        qsv_quality=args.qsv_quality,
        amf_qp=args.amf_qp,
        cpu_crf=args.cpu_crf,
    )

    print(f"Running benchmarks on {len(inputs)} video(s)...")
    results, results_path, summary_path = runner.run_and_write(
        inputs,
        output_dir=args.output_dir,
        settings=settings,
    )

    executed = sum(1 for result in results if not result.skipped)
    skipped = sum(1 for result in results if result.skipped)
    print(f"Done. Executed: {executed}, skipped: {skipped}")
    print(f"Results JSON: {results_path}")
    print(f"Summary CSV:  {summary_path}")
    print(f"Reports dir:  {args.output_dir / 'reports'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
