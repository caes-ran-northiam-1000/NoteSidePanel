from datetime import datetime, timedelta, timezone

from notesidepanel.utils.dates import format_absolute, format_note_date


def test_relative_minutes_and_hours() -> None:
    now = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
    assert format_note_date(now - timedelta(minutes=12), now) == "12m ago"
    assert format_note_date(now - timedelta(hours=3), now) == "3h ago"


def test_calendar_day_boundaries() -> None:
    now = datetime(2026, 12, 7, 0, 10, tzinfo=timezone.utc)
    yesterday = datetime(2026, 12, 6, 23, 50, tzinfo=timezone.utc)
    assert format_note_date(yesterday, now) == "Yesterday"


def test_absolute_date_includes_year_when_needed() -> None:
    now = datetime(2026, 12, 7, tzinfo=timezone.utc)
    old = datetime(2024, 3, 12, 14, 5, tzinfo=timezone.utc)
    assert format_absolute(old, now) == "12 Mar 2024"
    assert format_absolute(old, now, time=True) == "12 Mar 2024, 14:05"
