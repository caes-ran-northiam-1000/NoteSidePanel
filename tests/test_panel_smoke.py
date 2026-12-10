import pytest

pytest.importorskip("PySide6")

from notesidepanel import NoteItem, NoteSidePanel, PanelOptions


def test_panel_constructs_and_accepts_notes(qtbot) -> None:
    panel = NoteSidePanel(options=PanelOptions(settings_key=None))
    qtbot.addWidget(panel)
    panel.set_notes([NoteItem.new("First", "Body"), NoteItem.new("Second", "More")])
    assert len(panel.notes()) == 2
    assert len(panel.visible_ids()) == 2
    panel.select(panel.notes()[0].id)
    assert panel.selected_ids() == [panel.notes()[0].id]


def test_panel_display_only_emits_new_note_request(qtbot) -> None:
    panel = NoteSidePanel(options=PanelOptions(settings_key=None))
    qtbot.addWidget(panel)
    requested = []
    panel.newNoteRequested.connect(lambda: requested.append(True))
    panel.request_new_note()
    assert requested == [True]
