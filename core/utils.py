"""Text helpers shared by the scrapers."""

import datetime
import re

_AGE_UNITS = {
    "second": datetime.timedelta(seconds=1),
    "minute": datetime.timedelta(minutes=1),
    "hour": datetime.timedelta(hours=1),
    "day": datetime.timedelta(days=1),
    "week": datetime.timedelta(weeks=1),
    "month": datetime.timedelta(days=30),  # approximation
    "year": datetime.timedelta(days=365),  # approximation
}
_AGE_RE = re.compile(r"(\d+)\s+(second|minute|hour|day|week|month|year)s?\s+ago")
_COUNT_SUFFIXES = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}


def parse_age(text: str) -> datetime.date | None:
    """Turn YouTube age text into a date.

    Handles "3 weeks ago" and prefixed forms such as "Streamed 2 days ago".
    Months count as 30 days and years as 365. Returns None if no age is found.
    """
    match = _AGE_RE.search(text.lower())
    if not match:
        return None
    amount, unit = int(match.group(1)), match.group(2)
    return (datetime.datetime.now() - amount * _AGE_UNITS[unit]).date()


def parse_count(text: str) -> int:
    """Turn a view or subscriber count such as "1.5K views" or "No views" into an int.

    Returns 0 for empty or unreadable text.
    """
    if not text:
        return 0
    text = text.lower().replace(",", "").strip()
    if text.startswith("no "):
        return 0
    parts = text.split()
    if not parts:
        return 0
    token = parts[0]
    multiplier = _COUNT_SUFFIXES.get(token[-1], 1)
    if multiplier != 1:
        token = token[:-1]
    try:
        return int(float(token) * multiplier)
    except ValueError:
        return 0


def convert_to_keyword(title: str) -> str:
    """Turn a video title into a short search keyword.

    Lowercases, drops non-ASCII text, bracketed parts, anything after a "|" or dash,
    filler words such as "tutorial" or "full", and punctuation, then capitalizes.
    """
    clean = title.lower()
    clean = re.sub(r"[^\x00-\x7F]+", "", clean)
    clean = re.sub(r"\[.*?\]|\(.*?\)|\{.*?\}", "", clean)
    clean = re.sub(r"\s(\||\/\/|–|—).*$", "", clean)

    hype_words = [
        r"\bin seconds\b",
        r"\bsuper easy\b",
        r"\bwatch this before\b",
        r"\bhonest review\b",
        r"\bis it worth it\b",
        r"\bviral\b",
        r"\bmore clicks\b",
        r"\bmore views\b",
        r"\bbest ai\b",
        r"\btutorial\b",
        r"\bguide\b",
        r"\b202[0-9]\b",
        r"\bfor beginners\b",
        r"\bstep by step\b",
        r"\bfull\b",
    ]
    for pattern in hype_words:
        clean = re.sub(pattern, "", clean)

    clean = re.sub(r"[^a-z0-9\s]", "", clean)
    clean = re.sub(r"\s+", " ", clean).strip()

    return clean.capitalize()
