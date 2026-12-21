from typing import Any

from tools.keyword_analyzer.keyword_analyzer import KeywordAnalyzer, within_limits


def _row(title: str, matches: int) -> list:
    return [title, "found", 100, "channel", 0, "1 day ago", "10:00", matches, 1]


def _tags(rows: list, **kwargs: Any) -> list[str]:
    return [r[-1] for r in KeywordAnalyzer().add_tags(rows, **kwargs)]


def test_tags_by_match_count() -> None:
    rows = [_row("a", 0), _row("b", 1), _row("c", 2), _row("d", 3), _row("e", 4)]
    assert _tags(rows) == [
        "The Open Road",
        "High Priority - 1 Match",
        "High Priority - 2 Match",
        "3 Match",
        "Saturation",
    ]


def test_high_demand_needs_every_match_over_1000_views() -> None:
    rows = [_row("a", 4), _row("b", 4)]
    data = {"a": [{"views": 2000}] * 4, "b": [{"views": 2000}] * 3 + [{"views": 10}]}
    assert _tags(rows, all_matches_data=data) == ["Saturation - High Demand", "Saturation"]


def test_rejected_title_is_tagged() -> None:
    assert _tags([_row("a", 1)], rejected_titles={"a"}) == ["Rejected, High Priority - 1 Match"]


def test_within_limits() -> None:
    base: dict[str, Any] = dict(
        similarity=80,
        views=500,
        subs=1000,
        age_date=None,
        duration_seconds=600,
        similarity_threshold=0,
        min_views=0,
        max_subs=0,
        max_age_days=0,
        max_duration_seconds=0,
    )
    assert within_limits(**base)
    assert within_limits(**{**base, "max_subs": 1000})
    assert not within_limits(**{**base, "max_subs": 999})
    assert within_limits(**{**base, "subs": 0, "max_subs": 10})
    assert not within_limits(**{**base, "min_views": 501})
    assert not within_limits(**{**base, "similarity_threshold": 81})
    assert not within_limits(**{**base, "max_duration_seconds": 599})
