# NoteSidePanel

A reusable, modular note-list side panel for PySide6 desktop applications. It is designed to sit beside a host application's note editor, notebook tree, or workspace without taking ownership of the host's storage, encryption, synchronisation, or document model.

## Design principles

- **Host-owned data:** pass a `NoteProvider` or use the included memory/SQLite adapters.
- **Signal-first integration:** selection, activation, new-note requests, external actions, errors, and scope changes are exposed as Qt signals.
- **Composable modules:** the main panel is convenient on its own; optional features such as undo, drag-and-drop, thumbnails, Quick Look, saved searches, and inline rename can be installed separately.
- **Qt model/view:** a `QAbstractListModel`, `QSortFilterProxyModel`, `QListView`, and custom delegate keep thousands of notes practical without creating a widget per row.
- **Theme-aware:** rendering follows the widget palette and supports compact and comfortable density.

## Requirements and installation

Python 3.10+ and PySide6 6.5+ are required. From the project root:

```bash
python -m pip install -e ".[dev]"
```

For a runtime-only install, use `python -m pip install -e .`.

## Quick start

```python
from PySide6.QtWidgets import QApplication, QMainWindow
from notesidepanel import NoteItem, NoteSidePanel, PanelOptions

app = QApplication([])
window = QMainWindow()
panel = NoteSidePanel(options=PanelOptions(preview_lines=2))
panel.set_notes([
    NoteItem.new(title="Welcome", body="Your host application owns the editor and persistence."),
    NoteItem.new(title="Ideas", body="Search, sort, pin, and select notes here."),
])
panel.noteSelected.connect(lambda note_id: print("selected:", note_id))
panel.noteActivated.connect(lambda note_id: print("open in editor:", note_id))
window.setCentralWidget(panel)
window.resize(380, 620)
window.show()
app.exec()
```

## With a provider

The panel accepts a `NoteProvider` implementation. A ready-to-use in-memory provider is included:

```python
from PySide6.QtWidgets import QApplication
from notesidepanel import NoteSidePanel, PanelOptions
from notesidepanel.adapters import MemoryProvider, demo_notes

app = QApplication([])
provider = MemoryProvider(demo_notes())
panel = NoteSidePanel(provider, PanelOptions(show_tags=True))
panel.show()
app.exec()
```

`SqliteProvider` is an optional lightweight persistence adapter. A production host can instead implement the protocol and keep its own database, sync, encryption, and access-control policies.

## Optional features

```python
from notesidepanel.features import install_all

controllers = install_all(
    panel,
    undo=True,
    drag_drop=True,
    quick_look=True,
    saved_searches=True,
    inline_rename=True,
    thumbnails=False,
)
```

Each feature can also be imported and installed individually. `install_all()` installs undo first because it wraps the provider; thumbnails remain opt-in because they decode local image files asynchronously.

## Main public API

- `NoteSidePanel(provider=None, options=None)` — composite widget.
- `NoteItem` — immutable note view model; use `NoteItem.new(...)` and `with_changes(...)`.
- `PanelOptions` — immutable appearance and behavior configuration.
- `NoteProvider` / `Scope` — host integration contract and active list scope.
- `NoteListView`, `NoteDelegate`, and the lower-level model classes — available from their subpackages when a host wants to compose its own UI.

The panel emits signals rather than assuming what an action means to the host. For example, sharing, export, moving between notebooks, and opening a new window remain host responsibilities. The panel displays note state; it does not encrypt or synchronise note content.

## Tests and examples

Run tests with `python -m pytest`. The `examples/` directory contains a minimal panel, an undo/drag-and-drop demonstration, and a custom-provider example. GUI tests use Qt's offscreen platform when run in headless environments.

## Package layout

```text
src/notesidepanel/
  core/       immutable data, enums, options, provider protocol, MIME helpers
  model/      list model, filtering/sorting proxy, grouping, snippets
  view/       list view, delegate, search highlighting, badges, empty states
  widgets/    NoteSidePanel and composable toolbar controls
  actions/    action registry, context menu, keyboard shortcuts
  features/   opt-in undo, drag/drop, thumbnails, Quick Look, saved searches, rename
  adapters/   memory and SQLite providers
  theme/      palette, icon registry, density tokens
  settings/   defensive QSettings persistence
  utils/      text, dates, debounce
```

## License

MIT. See [LICENSE](LICENSE).
