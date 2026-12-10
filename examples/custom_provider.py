"""A tiny host-owned provider example."""
from __future__ import annotations

import sys
from datetime import datetime, timezone

from PySide6.QtWidgets import QApplication, QMainWindow

from notesidepanel import NoteItem, NoteSidePanel, PanelOptions, Scope


class HostMemoryProvider:
    """Example adapter showing the contract a host application implements."""

    def __init__(self) -> None:
        self._items = {
            item.id: item for item in (
                NoteItem.new("Host document A", "Loaded from the host application's data layer."),
                NoteItem.new("Host document B", "The panel emits events; the host owns the editor."),
            )
        }

    def list_notes(self, scope: Scope):
        return list(self._items.values())

    def get_note(self, note_id: str):
        return self._items.get(note_id)

    def create_note(self, scope: Scope):
        note = NoteItem.new()
        self._items[note.id] = note
        return note

    def update_note(self, note: NoteItem):
        self._items[note.id] = note
        return note

    def rename_note(self, note_id: str, title: str):
        item = self._items[note_id].with_changes(title=title, modified=datetime.now(timezone.utc))
        self._items[note_id] = item
        return item

    def set_pinned(self, note_id: str, pinned: bool):
        return self.update_note(self._items[note_id].with_changes(pinned=pinned))

    def set_locked(self, note_id: str, locked: bool):
        return self.update_note(self._items[note_id].with_changes(locked=locked))

    def move_to_notebook(self, note_ids, notebook_id):
        for note_id in note_ids:
            self.update_note(self._items[note_id].with_changes(notebook_id=notebook_id))

    def duplicate_note(self, note_id: str):
        source = self._items[note_id]
        duplicate = source.with_changes(id=NoteItem.new().id, title=f"{source.display_title} copy")
        self._items[duplicate.id] = duplicate
        return duplicate

    def trash_notes(self, note_ids):
        for note_id in note_ids:
            self.update_note(self._items[note_id].with_changes(trashed=True))

    def restore_notes(self, note_ids):
        for note_id in note_ids:
            self.update_note(self._items[note_id].with_changes(trashed=False))

    def purge_notes(self, note_ids):
        for note_id in note_ids:
            self._items.pop(note_id, None)

    def reorder(self, ordered_ids):
        for order, note_id in enumerate(ordered_ids):
            if note_id in self._items:
                self.update_note(self._items[note_id].with_changes(sort_order=order))


def main() -> int:
    app = QApplication(sys.argv)
    provider = HostMemoryProvider()
    panel = NoteSidePanel(provider, PanelOptions(settings_key=None))
    panel.noteActivated.connect(lambda note_id: print("Host should open:", note_id))
    window = QMainWindow()
    window.setCentralWidget(panel)
    window.setWindowTitle("NoteSidePanel — Custom Provider")
    window.resize(360, 600)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
