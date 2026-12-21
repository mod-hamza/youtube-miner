import datetime

import pytest

from core.utils import convert_to_keyword, parse_age, parse_count


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1.5K views", 1500),
        ("2M subscribers", 2_000_000),
        ("1,234 views", 1234),
        ("No views", 0),
        ("", 0),
        ("garbage", 0),
    ],
)
def test_parse_count(text: str, expected: int) -> None:
    assert parse_count(text) == expected


@pytest.mark.parametrize(
    ("text", "days"),
    [
        ("3 days ago", 3),
        ("1 week ago", 7),
        ("Streamed 2 days ago", 2),
        ("Premiered 1 month ago", 30),
        ("2 years ago", 730),
    ],
)
def test_parse_age(text: str, days: int) -> None:
    expected = datetime.date.today() - datetime.timedelta(days=days)
    assert parse_age(text) == expected


def test_parse_age_unknown() -> None:
    assert parse_age("") is None
    assert parse_age("Live now") is None


def test_convert_to_keyword() -> None:
    assert convert_to_keyword("How to Bake Bread (2024) | Easy Tutorial") == "How to bake bread"
