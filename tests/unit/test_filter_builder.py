from app.domain.models.keep_interval import KeepInterval
from app.infrastructure.ffmpeg.filter_builder import build_trim_concat_filter


def test_build_trim_concat_filter_two_segments() -> None:
    keep = [
        KeepInterval(start=0.0, end=10.0),
        KeepInterval(start=12.0, end=25.0),
    ]
    graph = build_trim_concat_filter(keep)
    assert "trim=start=0:end=10" in graph
    assert "trim=start=12:end=25" in graph
    assert "concat=n=2:v=1:a=1[outv][outa]" in graph


def test_build_trim_concat_filter_single_segment() -> None:
    keep = [KeepInterval(start=1.5, end=8.25)]
    graph = build_trim_concat_filter(keep)
    assert "atrim=start=1.5:end=8.25" in graph
    assert "concat=n=1:v=1:a=1" in graph
