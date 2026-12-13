from __future__ import annotations

import csv
import json
from datetime import UTC, datetime
from pathlib import Path

from app.domain.models.benchmark_result import BenchmarkResult


class BenchmarkReportWriter:
    def __init__(self, output_dir: Path) -> None:
        self._output_dir = output_dir
        self._reports_dir = output_dir / "reports"

    @property
    def output_dir(self) -> Path:
        return self._output_dir

    def write(self, results: list[BenchmarkResult]) -> tuple[Path, Path]:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._reports_dir.mkdir(parents=True, exist_ok=True)

        results_path = self._output_dir / "results.json"
        summary_path = self._output_dir / "summary.csv"

        payload = {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "result_count": len(results),
            "results": [result.to_dict() for result in results],
        }
        results_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self._write_summary_csv(summary_path, results)
        self._write_markdown_report(results)

        return results_path, summary_path

    def _write_summary_csv(self, path: Path, results: list[BenchmarkResult]) -> None:
        fieldnames = [
            "input_path",
            "strategy",
            "encoder",
            "skipped",
            "analysis_time",
            "processing_time",
            "total_time",
            "original_duration",
            "final_duration",
            "removed_duration",
            "output_size",
            "width",
            "height",
            "fps",
            "audio_sync_ok",
            "silence_count",
            "keep_segment_count",
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for result in results:
                writer.writerow(
                    {
                        "input_path": result.input_path,
                        "strategy": result.strategy,
                        "encoder": result.encoder,
                        "skipped": result.skipped,
                        "analysis_time": f"{result.analysis_time:.3f}",
                        "processing_time": f"{result.processing_time:.3f}",
                        "total_time": f"{result.total_time:.3f}",
                        "original_duration": f"{result.original_duration:.3f}",
                        "final_duration": f"{result.final_duration:.3f}",
                        "removed_duration": f"{result.removed_duration:.3f}",
                        "output_size": result.output_size,
                        "width": result.width,
                        "height": result.height,
                        "fps": f"{result.fps:.3f}",
                        "audio_sync_ok": result.audio_sync_ok,
                        "silence_count": result.silence_count,
                        "keep_segment_count": result.keep_segment_count,
                    }
                )

    def _write_markdown_report(self, results: list[BenchmarkResult]) -> None:
        timestamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
        report_path = self._reports_dir / f"benchmark_{timestamp}.md"
        lines = [
            "# SilentCut Benchmark Report",
            "",
            f"Generated: {datetime.now(tz=UTC).isoformat()}",
            "",
            "| Input | Strategy | Encoder | Total (s) | Removed (s) | Size (bytes) | Sync OK |",
            "|---|---|---|---:|---:|---:|---|",
        ]
        for result in results:
            if result.skipped:
                lines.append(
                    f"| `{Path(result.input_path).name}` | {result.strategy} | "
                    f"{result.skip_reason or 'skipped'} | - | - | - | - |"
                )
                continue
            lines.append(
                f"| `{Path(result.input_path).name}` | {result.strategy} | {result.encoder} | "
                f"{result.total_time:.2f} | {result.removed_duration:.2f} | "
                f"{result.output_size} | {result.audio_sync_ok} |"
            )
        report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
