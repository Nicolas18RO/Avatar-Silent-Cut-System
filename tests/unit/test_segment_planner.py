import pytest

from app.domain.models.silence_interval import SilenceInterval
from app.domain.planners.segment_planner import SegmentPlanner
from app.domain.rules.errors import ValidationError


@pytest.fixture
def planner() -> SegmentPlanner:
    return SegmentPlanner()


def test_plan_matches_tech_design_example(planner: SegmentPlanner) -> None:
    """Tech Design §10: silences 10-12 and 25-28 on a 40s video."""
    silences = [
        SilenceInterval(start=10.0, end=12.0, duration=2.0),
        SilenceInterval(start=25.0, end=28.0, duration=3.0),
    ]
    keep = planner.plan(40.0, silences, pre_margin=0.0, post_margin=0.0)
    assert [(k.start, k.end) for k in keep] == [(0.0, 10.0), (12.0, 25.0), (28.0, 40.0)]


def test_plan_applies_margins_to_shrink_removal(planner: SegmentPlanner) -> None:
    silences = [SilenceInterval(start=10.2, end=11.5, duration=1.3)]
    keep = planner.plan(20.0, silences, pre_margin=0.1, post_margin=0.1)
    assert keep[0].start == pytest.approx(0.0)
    assert keep[0].end == pytest.approx(10.3)
    assert keep[1].start == pytest.approx(11.4)
    assert keep[1].end == pytest.approx(20.0)


def test_plan_no_silences_keeps_full_duration(planner: SegmentPlanner) -> None:
    keep = planner.plan(30.0, [], pre_margin=0.1, post_margin=0.1)
    assert len(keep) == 1
    assert keep[0].start == 0.0
    assert keep[0].end == 30.0


def test_plan_merges_overlapping_silences(planner: SegmentPlanner) -> None:
    silences = [
        SilenceInterval(start=5.0, end=8.0, duration=3.0),
        SilenceInterval(start=7.0, end=10.0, duration=3.0),
    ]
    keep = planner.plan(20.0, silences, pre_margin=0.0, post_margin=0.0)
    assert [(k.start, k.end) for k in keep] == [(0.0, 5.0), (10.0, 20.0)]


def test_plan_margin_can_eliminate_short_silence(planner: SegmentPlanner) -> None:
    silences = [SilenceInterval(start=4.0, end=4.3, duration=0.3)]
    keep = planner.plan(10.0, silences, pre_margin=0.2, post_margin=0.2)
    assert len(keep) == 1
    assert keep[0].end == 10.0


def test_plan_rejects_invalid_duration(planner: SegmentPlanner) -> None:
    with pytest.raises(ValidationError, match="Duration must be positive"):
        planner.plan(0.0, [], pre_margin=0.0, post_margin=0.0)


def test_plan_rejects_negative_margin(planner: SegmentPlanner) -> None:
    with pytest.raises(ValidationError, match="Margins must be non-negative"):
        planner.plan(10.0, [], pre_margin=-0.1, post_margin=0.0)
