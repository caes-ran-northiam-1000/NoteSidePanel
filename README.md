# NoteSidePanel

A reusable, modular note-list side panel for PySide6 desktop applications. It is designed to sit beside a host application's note editor, notebook tree, or workspace without taking ownership of the host's storage, encryption, synchronisation, or document model.

## Table of Contents

- [Overview](#overview)
- [Design Principles](#design-principles)
- [Requirements and Installation](#requirements-and-installation)
- [Quick Start](#quick-start)
- [With a Provider](#with-a-provider)
- [Optional Features](#optional-features)
- [Main Public API](#main-public-api)
- [Architecture](#architecture)
- [Package Layout](#package-layout)
- [Testing and Examples](#testing-and-examples)
- [License](#license)

## Overview

NoteSidePanel is a Qt-based note list component that provides a professional, feature-rich note browsing experience. It's designed to be integrated into existing desktop applications without requiring changes to the host's data architecture.

### Key Characteristics

- **Host-owned data**: The panel doesn't own storage, encryption, or sync—host provides data via `NoteProvider`
- **Signal-first integration**: All actions (selection, activation, new-note, etc.) are Qt signals
- **Composable modules**: Optional features (undo, drag-drop, thumbnails, etc.) can be installed separately
- **Qt model/view**: Efficient `QAbstractListModel`/`QSortFilterProxyModel` for thousands of notes
- **Theme-aware**: Follows widget palette with compact/comfortable density options

## Design Principles

### Host-Owned Data

The panel receives notes through a `NoteProvider` protocol. The host can:
- Use the included `MemoryProvider` for in-memory notes
- Use the included `SqliteProvider` for lightweight persistence
- Implement a custom provider to integrate with existing databases, sync, encryption, or access control

### Signal-First Integration

All user actions are emitted as Qt signals:
- `noteSelected`: User selected a note
- `noteActivated`: User double-clicked or pressed Enter to open a note
- `newNoteRequested`: User requested a new note
- `externalAction`: Custom action triggered (share, export, etc.)
- `errorOccurred`: An error occurred

### Composable Modules

The core panel works standalone. Optional features:
- **Undo**: Wraps provider with undo/redo capability
- **Drag-and-drop**: Reorder notes via drag
- **Quick Look**: macOS Quick Look preview
- **Saved searches**: Persistent search queries
- **Inline rename**: Rename notes in-place
- **Thumbnails**: Asynchronous image thumbnails (opt-in due to file decoding)

### Qt Model/View

Uses Qt's model/view architecture:
- `QAbstractListModel`: Efficient data model
- `QSortFilterProxyModel`: Filtering and sorting
- `QListView` with custom delegate: Rendering without widget-per-row overhead
- Handles thousands of notes efficiently

### Theme-Aware

Rendering follows the widget palette and supports:
- Compact density for dense layouts
- Comfortable density for spacious layouts
- Automatic theme adaptation

## Requirements and Installation

### Requirements

- Python 3.10+
- PySide6 6.5+

### Installation

From the project root:

```bash
python -m pip install -e ".[dev]"
```

For runtime-only install:

```bash
python -m pip install -e .
```

## Quick Start

### Basic Usage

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

## With a Provider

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

### SQLite Provider

`SqliteProvider` is an optional lightweight persistence adapter:

```python
from notesidepanel.adapters import SqliteProvider

provider = SqliteProvider("path/to/database.db")
panel = NoteSidePanel(provider)
```

### Custom Provider

A production host can implement the `NoteProvider` protocol to integrate with existing systems:

```python
from notesidepanel.core import NoteProvider, NoteItem, Scope

class CustomProvider(NoteProvider):
    def get_notes(self, scope: Scope) -> list[NoteItem]:
        # Return notes from your storage
        pass

    def add_note(self, note: NoteItem) -> NoteItem:
        # Add note to your storage
        pass

    def update_note(self, note: NoteItem) -> NoteItem:
        # Update note in your storage
        pass

    def delete_note(self, note_id: str) -> bool:
        # Delete note from your storage
        pass
```

## Optional Features

### Install All Features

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

### Individual Features

Each feature can be imported and installed individually:

```python
from notesidepanel.features import UndoFeature, DragDropFeature

undo = UndoFeature(panel)
drag_drop = DragDropFeature(panel)
```

`install_all()` installs undo first because it wraps the provider. Thumbnails remain opt-in because they decode local image files asynchronously.

## Main Public API

### Core Classes

| Class | Purpose |
|-------|---------|
| `NoteSidePanel(provider=None, options=None)` | Composite widget for note list |
| `NoteItem` | Immutable note view model; use `NoteItem.new(...)` and `with_changes(...)` |
| `PanelOptions` | Immutable appearance and behavior configuration |
| `NoteProvider` | Host integration contract |
| `Scope` | Active list scope (filter/sort state) |

### Lower-Level Components

Available from subpackages when a host wants to compose its own UI:
- `NoteListView`: List view widget
- `NoteDelegate`: Custom delegate for rendering
- Model classes: `NoteListModel`, `NoteSortFilterProxyModel`, `NoteGrouping`

### Signals

The panel emits signals rather than assuming what an action means to the host:

- `noteSelected(str)`: Note selected
- `noteActivated(str)`: Note double-clicked/Enter pressed
- `newNoteRequested()`: User requested new note
- `externalAction(str, Any)`: Custom action triggered
- `errorOccurred(str)`: Error occurred

Host responsibilities:
- Sharing, export, moving between notebooks, opening new windows
- The panel displays note state; it does not encrypt or synchronise note content

## Architecture

### Data Flow

```
Host Application
    ↓ (provides NoteProvider)
NoteSidePanel
    ↓ (uses QAbstractListModel)
QListView + NoteDelegate
    ↓ (renders)
User Interface
```

### Module Organization

- The panel is a convenience composite widget
- Lower-level components can be used independently
- Features are optional and composable

## Package Layout

```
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

## Testing and Examples

### Run Tests

```bash
python -m pytest
```

### Examples

The `examples/` directory contains:
- Minimal panel example
- Undo/drag-and-drop demonstration
- Custom-provider example

GUI tests use Qt's offscreen platform when run in headless environments.

## License

MIT. See [LICENSE](LICENSE).
