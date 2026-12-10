from notesidepanel.adapters import MemoryProvider, SqliteProvider
from notesidepanel.core.enums import ScopeKind
from notesidepanel.core.note_item import NoteItem
from notesidepanel.core.protocols import Scope


def test_memory_provider_crud_and_scopes() -> None:
    note = NoteItem.new("Plan", "Body", tags=("work",), notebook_id="work")
    provider = MemoryProvider([note])
    stored = provider.list_notes(Scope.all())[0]
    assert stored.id == note.id
    provider.set_pinned(note.id, True)
    assert provider.list_notes(Scope(ScopeKind.PINNED, label="Pinned"))[0].pinned
    provider.trash_notes([note.id])
    assert provider.list_notes(Scope.trash())[0].trashed
    provider.restore_notes([note.id])
    assert provider.get_note(note.id).trashed is False


def test_sqlite_provider_round_trip_and_update(tmp_path) -> None:
    db_path = tmp_path / "notes.db"
    note = NoteItem.new("Original", "Body", tags=("personal",), notebook_id="home")
    with SqliteProvider(db_path) as provider:
        provider.add(note)
        updated = provider.update_note(note.with_changes(title="Updated", body="New body", pinned=True))
        assert updated.title == "Updated"
        assert updated.body == "New body"
        assert updated.pinned is True
        assert updated.tags == ("personal",)
        assert provider.list_notes(Scope(ScopeKind.NOTEBOOK, "home", "Home"))[0].id == note.id
    with SqliteProvider(db_path) as reopened:
        assert reopened.get_note(note.id).title == "Updated"
