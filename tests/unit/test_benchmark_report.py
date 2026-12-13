from pathlib import Path

from app.application.services.benchmark_report import BenchmarkReportWriter
from app.domain.models.benchmark_result import BenchmarkResult


def test_benchmark_report_writer_creates_files(tmp_path: Path) -> None:
    results = [
        BenchmarkResult(
            input_path="C:/videos/sample.mp4",
            strategy="cpu",
            encoder="libx264",
            analysis_time=1.0,
            processing_time=2.5,
            total_time=3.5,
            original_duration=10.0,
            final_duration=9.0,
            removed_duration=1.0,
            output_size=12345,
            output_path=str(tmp_path / "out.mp4"),
            width=640,
            height=360,
            fps=30.0,
            audio_sync_ok=True,
            silence_count=2,
            keep_segment_count=3,
        ),
        BenchmarkResult(
            input_path="C:/videos/sample.mp4",
            strategy="stream_copy",
            encoder="n/a",
            analysis_time=1.0,
            processing_time=0.0,
            total_time=1.0,
            original_duration=10.0,
            final_duration=10.0,
            removed_duration=0.0,
            output_size=0,
            output_path="",
            width=640,
            height=360,
            fps=30.0,
            audio_sync_ok=True,
            silence_count=2,
            keep_segment_count=3,
            skipped=True,
            skip_reason="stream copy only valid when no silence is removed",
        ),
    ]

    writer = BenchmarkReportWriter(tmp_path)
    results_path, summary_path = writer.write(results)

    assert results_path.exists()
    assert summary_path.exists()
    assert (tmp_path / "reports").exists()
    assert '"strategy": "cpu"' in results_path.read_text(encoding="utf-8")
    assert "stream_copy" in summary_path.read_text(encoding="utf-8")
