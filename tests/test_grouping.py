from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("PySide6")

from notesidepanel.core.enums import DateMode, SortMode
from notesidepanel.core.note_item import NoteItem
from notesidepanel.model.grouping import section_for, section_label


def test_section_labels_for_recent_dates() -> None:
    now = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
    assert section_label(now, now) == "Today"
    assert section_label(now - timedelta(days=1), now) == "Yesterday"
    assert section_label(now - timedelta(days=4), now) == "Previous 7 Days"


def test_pinned_group_precedes_regular_notes() -> None:
    now = datetime.now(timezone.utc)
    pinned = NoteItem.new("Pinned", pinned=True)
    regular = NoteItem.new("Regular")
    args = (SortMode.MODIFIED, DateMode.AUTO, True, False, now)
    assert section_for(pinned, *args) == "Pinned"
    assert section_for(regular, *args) == "Notes"
