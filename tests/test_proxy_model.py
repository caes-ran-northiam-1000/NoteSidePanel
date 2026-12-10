from datetime import datetime, timezone

import pytest

pytest.importorskip("PySide6")

from notesidepanel.core.enums import SortMode
from notesidepanel.core.note_item import NoteItem
from notesidepanel.model.note_list_model import NoteListModel
from notesidepanel.model.proxy_model import NoteFilterProxyModel, NoteFilters
from notesidepanel.core.options import PanelOptions


def test_proxy_search_filters_and_sorts(qtbot) -> None:
    source = NoteListModel([
        NoteItem.new("Zebra", "A note about the river", modified=datetime(2026, 1, 1, tzinfo=timezone.utc)),
        NoteItem.new("Café", "A note about coffee", tags=("home",)),
        NoteItem.new("Archive", "Not in normal scope", archived=True),
    ])
    proxy = NoteFilterProxyModel(PanelOptions(default_sort=SortMode.TITLE))
    proxy.setSourceModel(source)
    assert proxy.rowCount() == 2
    proxy.set_query("cafe")
    assert proxy.rowCount() == 1
    assert proxy.index(0, 0).data() == "Café"
    proxy.set_query("")
    proxy.set_filters(NoteFilters(tag="home"))
    assert proxy.rowCount() == 1


def test_source_model_rejects_duplicate_ids() -> None:
    first = NoteItem(id="fixed", title="One")
    second = NoteItem(id="fixed", title="Two")
    with pytest.raises(ValueError, match="duplicate note id"):
        NoteListModel([first, second])
