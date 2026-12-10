#!/usr/bin/env python3
"""NoteSidePanel feature showcase.

Run from the NoteSidePanel project root:

    source .venv/bin/activate
    python demo.py

The demo uses the bundled SQLite provider so edits survive restarts. It creates
sample data and a few small thumbnail images on first run. All storage, editing,
export, sharing and notebook-move behavior in this file belongs to the demo host;
NoteSidePanel itself remains a reusable list/panel component.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

# Allow `python demo.py` from a source checkout without requiring `pip install -e .`
# (PySide6 itself must still be installed in the active environment.)
PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = PROJECT_ROOT / "src"
if SOURCE_ROOT.is_dir() and str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from PySide6.QtCore import Qt, QStandardPaths, QSize
from PySide6.QtGui import QAction, QColor, QFont, QImage, QPainter, QPen, QKeySequence, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QToolBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from notesidepanel import (
    ActionId,
    NoteItem,
    NoteSidePanel,
    PanelOptions,
    Scope,
    ScopeKind,
    SortMode,
    SyncState,
)
from notesidepanel.adapters import SqliteProvider, demo_notes
from notesidepanel.features import install_all
from notesidepanel.features.drag_drop import NoteDropFilter
from notesidepanel.features.saved_searches import default_smart_filters


SCOPE_ROLE = int(Qt.ItemDataRole.UserRole) + 41
NOTEBOOK_ROLE = int(Qt.ItemDataRole.UserRole) + 42
HAS_NOTEBOOK_ROLE = int(Qt.ItemDataRole.UserRole) + 43


# ---------------------------------------------------------------------------
# Demo data and thumbnail creation
# ---------------------------------------------------------------------------
def app_data_dir() -> Path:
    location = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    path = Path(location) if location else Path.home() / ".notesidepanel-demo"
    path.mkdir(parents=True, exist_ok=True)
    return path


def make_thumbnail(folder: Path, filename: str, base: str, accent: str, mark: str) -> str:
    """Create a simple local illustration for the async thumbnail feature."""
    path = folder / filename
    if path.exists():
        return str(path)

    side = 320
    image = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(base))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(accent))
    painter.drawRoundedRect(34, 34, 252, 252, 46, 46)
    painter.setBrush(QColor(255, 255, 255, 42))
    painter.drawEllipse(168, 66, 92, 92)
    painter.setPen(QPen(QColor("#FFFFFF"), 9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(76, 206, 244, 206)
    painter.drawLine(76, 238, 194, 238)
    painter.setPen(QColor("#FFFFFF"))
    font = QFont("Arial", 56, QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(76, 154, mark)
    painter.end()
    image.save(str(path), "PNG")
    return str(path)


def build_demo_notes(asset_dir: Path) -> list[NoteItem]:
    notes = list(demo_notes())
    thumbnails = {
        "Welcome to NoteSidePanel": make_thumbnail(asset_dir, "welcome.png", "#243447", "#4C7C9E", "N"),
        "Project ideas": make_thumbnail(asset_dir, "ideas.png", "#4B3B27", "#C18A35", "✦"),
        "Trip to Pokhara": make_thumbnail(asset_dir, "pokhara.png", "#1D4C50", "#2C9B91", "↗"),
    }
    notes = [
        note.with_changes(thumbnail_path=thumbnails[note.title], has_attachments=True)
        if note.title in thumbnails else note
        for note in notes
    ]

    now = datetime.now(timezone.utc)
    extra = [
        ("Reading list: systems design", "Books and articles about architecture, distributed systems, and data modelling.", "work", "research"),
        ("Research notes: human memory", "Working notes on attention, recall, retrieval cues, and the limits of eyewitness memory.", "research", "psychology"),
        ("Interface principles", "Reduce visual noise. Keep hierarchy clear. Make important actions discoverable without making every action prominent.", "design", "work"),
        ("Weekend plan", "A slow morning, a long walk, and time set aside for reading.", "home", "personal"),
        ("Questions to investigate", "Which assumptions are doing the most work? What evidence would change the conclusion?", "research", "ideas"),
        ("Writing fragments", "A collection of phrases, outlines, and unfinished paragraphs worth revisiting.", "writing", "personal"),
        ("Release checklist", "- [x] Run unit tests\n- [x] Check packaging\n- [ ] Review accessibility\n- [ ] Prepare release notes", "work", "checklist"),
        ("Field observations", "Small observations from the day. Keep the record factual and separate it from interpretation.", "journal", "personal"),
        ("A note with a long title that should truncate cleanly in a narrow list", "This entry exists to demonstrate elision and the full-title tooltip in the list view.", "design", "testing"),
        ("Database migration reminders", "Check schema versioning, transaction boundaries, and rollback behavior before changing the storage format.", "work", "engineering"),
        ("Ideas for later", "Saved searches, keyboard-first navigation, and a small command palette for common actions.", "ideas", "design"),
        ("Travel packing", "- [ ] Notebook\n- [ ] Charger\n- [ ] Headphones\n- [ ] Comfortable shoes", "travel", "checklist"),
        ("Meeting follow-up", "Send the summary, confirm ownership, and record the next review date.", "work", "meetings"),
        ("Learning notes: Python", "Dataclasses, protocols, type narrowing, context managers, and small composable modules.", "learning", "engineering"),
        ("Private journal entry", "This note is marked as locked in the demo. The flag is illustrative only; it is not encryption.", "journal", "personal"),
        ("Concept: local-first software", "The application should remain useful offline and make synchronisation an explicit layer rather than a hidden assumption.", "research", "architecture"),
        ("Recipe: ginger tea", "Fresh ginger, water, and a little lemon. Simmer gently and adjust to taste.", "home", "recipes"),
        ("Draft: documentation", "Explain the public API first, then show a minimal integration, then list optional capabilities.", "work", "writing"),
        ("Sync edge cases", "Test stale updates, concurrent edits, duplicate identifiers, and recovery after a failed write.", "engineering", "work"),
        ("Design review", "Check spacing, keyboard focus, selected-row contrast, and behavior when the panel is collapsed.", "design", "work"),
        ("Archive candidate", "An old note that can be archived and later restored from the Archive scope.", "personal", "reference"),
        ("Inbox thought", "Capture first. Organise later. Keep the capture path fast.", "inbox", "ideas"),
    ]
    for index, (title, body, tag_a, tag_b) in enumerate(extra):
        modified = now - timedelta(hours=(index * 7) % 90, days=index % 13)
        created = modified - timedelta(days=2 + (index % 20))
        notes.append(NoteItem.new(
            title,
            body,
            created=created,
            modified=modified,
            tags=(tag_a, tag_b),
            notebook_id="work" if tag_a in {"work", "research", "engineering", "design"} else "personal",
            pinned=index in {2, 10},
            locked=title == "Private journal entry",
            has_attachments=title in {"Design review", "Travel packing"},
            checklist_done=2 if title == "Release checklist" else 0,
            checklist_total=4 if title == "Release checklist" else 0,
            sync_state=SyncState.CONFLICT if title == "Sync edge cases" else SyncState.LOCAL,
        ))

    return notes


def seed_database(provider: SqliteProvider, asset_dir: Path) -> None:
    """Seed only a truly empty demo database; preserve the user's demo edits."""
    scopes = (
        Scope.all(),
        Scope(ScopeKind.ARCHIVE, None, "Archive"),
        Scope.trash(),
    )
    if any(provider.list_notes(scope) for scope in scopes):
        return
    provider.add_many(build_demo_notes(asset_dir))


# ---------------------------------------------------------------------------
# Main demo host window
# ---------------------------------------------------------------------------
class NoteSidePanelDemo(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("NoteSidePanel — Full Feature Showcase")
        self.resize(1420, 850)
        self.setMinimumSize(QSize(1050, 650))

        self._data_dir = app_data_dir()
        self._db_path = self._data_dir / "notesidepanel_demo.sqlite3"
        self._provider = SqliteProvider(self._db_path)
        seed_database(self._provider, self._data_dir)

        enabled_actions = set(PanelOptions().enabled_actions)
        enabled_actions.update({ActionId.OPEN_NEW_WINDOW, ActionId.COPY_LINK, ActionId.SHARE})
        options = PanelOptions(
            header_title="All Notes",
            default_sort=SortMode.MODIFIED,
            sort_descending=True,
            pinned_first=True,
            group_by_date=True,
            show_tags=True,
            show_thumbnails=True,
            preview_lines=2,
            density=PanelOptions().density,
            multi_select=True,
            inline_rename=True,
            confirm_delete=False,
            min_width=270,
            default_width=380,
            max_width=500,
            collapsible=True,
            settings_key="NoteSidePanel/DemoPanel",
            enabled_actions=frozenset(enabled_actions),
        )
        self.panel = NoteSidePanel(self._provider, options)

        # install_all installs undo first (it wraps the provider), then the other
        # independent feature controllers.
        self.features = install_all(
            self.panel,
            undo=True,
            drag_drop=True,
            quick_look=True,
            saved_searches=True,
            inline_rename=True,
            thumbnails=True,
        )
        self.undo_controller = self.features.get("undo")
        self.drag_controller = self.features.get("drag_drop")
        self.saved_search_controller = self.features.get("saved_searches")
        self.thumbnail_controller = self.features.get("thumbnails")

        self._loaded_note_id: str | None = None
        self._loading_editor = False
        self._editor_dirty = False
        self._build_ui()
        self._build_menus()
        self._connect_signals()
        self._populate_navigation()
        self._update_database_label()

        visible = self.panel.visible_ids()
        if visible:
            self.panel.select(visible[0])
        else:
            self._show_empty_editor()

        self.statusBar().showMessage(
            "Tip: Space = Quick Look  •  F2 = rename  •  Ctrl/Cmd+F = search  •  choose Manual sort to drag-reorder"
        )

    # ---- UI -----------------------------------------------------------
    def _build_ui(self) -> None:
        root = QWidget(self)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(10)

        self.navigation = QTreeWidget(root)
        self.navigation.setHeaderHidden(True)
        self.navigation.setRootIsDecorated(False)
        self.navigation.setIndentation(14)
        self.navigation.setUniformRowHeights(True)
        self.navigation.setMinimumWidth(170)
        self.navigation.setMaximumWidth(220)
        self.navigation.setFrameShape(QFrame.Shape.NoFrame)
        self.navigation.setStyleSheet("QTreeWidget { padding: 5px; } QTreeWidget::item { padding: 5px 3px; }")

        nav_frame = QFrame(root)
        nav_layout = QVBoxLayout(nav_frame)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(6)
        nav_title = QLabel("LIBRARY", nav_frame)
        nav_title.setObjectName("sectionTitle")
        nav_title.setContentsMargins(8, 4, 0, 2)
        nav_layout.addWidget(nav_title)
        nav_layout.addWidget(self.navigation, 1)

        self.editor = self._build_editor(root)

        layout.addWidget(nav_frame, 0)
        layout.addWidget(self.panel, 0)
        layout.addWidget(self.editor, 1)
        self.setCentralWidget(root)

        toolbar = QToolBar("Note actions", self)
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(toolbar)
        self.toolbar = toolbar

        self.act_new = QAction("New", self)
        self.act_new.setToolTip("Create a note (Ctrl/Cmd+N)")
        self.act_new.triggered.connect(self.panel.request_new_note)
        toolbar.addAction(self.act_new)

        self.act_save = QAction("Save", self)
        self.act_save.setShortcut(QKeySequence("Ctrl+S"))
        self.act_save.triggered.connect(self._save_current)
        toolbar.addAction(self.act_save)
        toolbar.addSeparator()

        self.act_pin = QAction("Pin", self)
        self.act_pin.triggered.connect(lambda: self.panel.perform(ActionId.PIN))
        toolbar.addAction(self.act_pin)
        self.act_duplicate = QAction("Duplicate", self)
        self.act_duplicate.triggered.connect(lambda: self.panel.perform(ActionId.DUPLICATE))
        toolbar.addAction(self.act_duplicate)
        self.act_archive = QAction("Archive", self)
        self.act_archive.triggered.connect(lambda: self.panel.perform(ActionId.ARCHIVE))
        toolbar.addAction(self.act_archive)
        self.act_trash = QAction("Trash", self)
        self.act_trash.triggered.connect(lambda: self.panel.perform(ActionId.DELETE))
        toolbar.addAction(self.act_trash)

        toolbar.addSeparator()
        self.act_manual = QAction("Manual order", self)
        self.act_manual.setCheckable(True)
        self.act_manual.setToolTip("Enable manual sorting so notes can be reordered by dragging")
        self.act_manual.toggled.connect(self._toggle_manual_sort)
        toolbar.addAction(self.act_manual)

        if self.undo_controller is not None:
            toolbar.addSeparator()
            undo_action, redo_action = self.undo_controller.create_actions(self)
            undo_action.setText("Undo")
            redo_action.setText("Redo")
            toolbar.addAction(undo_action)
            toolbar.addAction(redo_action)
            self._undo_action = undo_action
            self._redo_action = redo_action

        self._actions_to_update = [self.act_save, self.act_pin, self.act_duplicate,
                                   self.act_archive, self.act_trash]

    def _build_editor(self, parent: QWidget) -> QWidget:
        frame = QFrame(parent)
        frame.setObjectName("editorFrame")
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(10)

        heading = QHBoxLayout()
        title_stack = QVBoxLayout()
        eyebrow = QLabel("HOST APPLICATION", frame)
        eyebrow.setObjectName("sectionTitle")
        title_stack.addWidget(eyebrow)
        self.editor_heading = QLabel("Note editor", frame)
        f = self.editor_heading.font()
        f.setPointSize(max(15, f.pointSize() + 3))
        f.setBold(True)
        self.editor_heading.setFont(f)
        title_stack.addWidget(self.editor_heading)
        heading.addLayout(title_stack, 1)
        self.note_state = QLabel("No selection", frame)
        self.note_state.setObjectName("stateLabel")
        heading.addWidget(self.note_state, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(heading)

        self.editor_meta = QLabel("Select a note in the panel to inspect it here.", frame)
        self.editor_meta.setWordWrap(True)
        self.editor_meta.setObjectName("mutedLabel")
        layout.addWidget(self.editor_meta)

        self.title_edit = QLineEdit(frame)
        self.title_edit.setPlaceholderText("Optional title — leave blank to use the first line of the note")
        self.title_edit.setClearButtonEnabled(True)
        layout.addWidget(self.title_edit)

        tags_row = QHBoxLayout()
        tags_label = QLabel("Tags", frame)
        tags_label.setMinimumWidth(42)
        self.tags_edit = QLineEdit(frame)
        self.tags_edit.setPlaceholderText("comma, separated, tags")
        tags_row.addWidget(tags_label)
        tags_row.addWidget(self.tags_edit, 1)
        layout.addLayout(tags_row)

        self.body_edit = QPlainTextEdit(frame)
        self.body_edit.setPlaceholderText("Write note content here. Markdown is stored as plain text.")
        self.body_edit.setTabChangesFocus(False)
        self.body_edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        layout.addWidget(self.body_edit, 1)

        footer = QHBoxLayout()
        self.editor_hint = QLabel("The host owns this editor and persists changes through the provider.", frame)
        self.editor_hint.setWordWrap(True)
        self.editor_hint.setObjectName("mutedLabel")
        footer.addWidget(self.editor_hint, 1)
        self.save_button = QPushButton("Save changes", frame)
        self.save_button.setDefault(True)
        self.save_button.clicked.connect(self._save_current)
        footer.addWidget(self.save_button)
        layout.addLayout(footer)

        for widget_signal in (self.title_edit.textChanged, self.tags_edit.textChanged,
                              self.body_edit.textChanged):
            widget_signal.connect(self._mark_editor_dirty)
        self._set_editor_enabled(False)
        return frame

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("File")
        file_menu.addAction(self.act_new)
        file_menu.addAction(self.act_save)
        file_menu.addSeparator()
        export_action = file_menu.addAction("Export selected as Markdown…")
        export_action.triggered.connect(lambda: self._export_markdown(self.panel.selected_ids()))
        file_menu.addSeparator()
        quit_action = file_menu.addAction("Quit")
        quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        quit_action.triggered.connect(self.close)

        edit_menu = self.menuBar().addMenu("Edit")
        if self.undo_controller is not None:
            edit_menu.addAction(self._undo_action)
            edit_menu.addAction(self._redo_action)
        edit_menu.addSeparator()
        rename_action = edit_menu.addAction("Rename selected note…")
        rename_action.setShortcut(QKeySequence("F2"))
        rename_action.triggered.connect(self.panel.begin_rename)
        select_all_action = edit_menu.addAction("Select all visible notes")
        select_all_action.setShortcut(QKeySequence.StandardKey.SelectAll)
        select_all_action.triggered.connect(self.panel.select_all)
        focus_search_action = edit_menu.addAction("Focus search")
        focus_search_action.setShortcut(QKeySequence("Ctrl+F"))
        focus_search_action.triggered.connect(self.panel.focus_search)

        view_menu = self.menuBar().addMenu("View")
        self.group_action = view_menu.addAction("Group by date")
        self.group_action.setCheckable(True)
        self.group_action.setChecked(self.panel.options.group_by_date)
        self.group_action.toggled.connect(lambda checked: self._change_options(group_by_date=checked))
        self.tags_action = view_menu.addAction("Show tag chips")
        self.tags_action.setCheckable(True)
        self.tags_action.setChecked(self.panel.options.show_tags)
        self.tags_action.toggled.connect(lambda checked: self._change_options(show_tags=checked))
        self.thumbnails_action = view_menu.addAction("Show thumbnails")
        self.thumbnails_action.setCheckable(True)
        self.thumbnails_action.setChecked(self.panel.options.show_thumbnails)
        self.thumbnails_action.toggled.connect(lambda checked: self._change_options(show_thumbnails=checked))
        self.density_action = view_menu.addAction("Toggle compact density")
        self.density_action.triggered.connect(self._toggle_density)

        demo_menu = self.menuBar().addMenu("Demo")
        details_action = demo_menu.addAction("What should I try?")
        details_action.triggered.connect(self._show_usage_guide)
        reset_action = demo_menu.addAction("Reset sample database…")
        reset_action.triggered.connect(self._reset_database)
        about_action = demo_menu.addAction("About NoteSidePanel")
        about_action.triggered.connect(self._show_about)

    # ---- signals and navigation ---------------------------------------
    def _connect_signals(self) -> None:
        self.navigation.itemClicked.connect(self._on_navigation_clicked)
        self.panel.noteSelected.connect(self._on_note_selected)
        self.panel.selectionIdsChanged.connect(self._on_selection_changed)
        self.panel.noteActivated.connect(self._on_note_activated)
        self.panel.actionRequested.connect(self._on_host_action)
        self.panel.noteCreated.connect(lambda _note_id: self.statusBar().showMessage("Created a note", 2500))
        self.panel.noteRenamed.connect(lambda _note_id, title: self.statusBar().showMessage(f"Renamed: {title}", 2500))
        self.panel.notesChanged.connect(lambda _ids: self._refresh_current_note())
        self.panel.notesRemoved.connect(lambda _ids: self._sync_editor_to_selection())
        self.panel.errorOccurred.connect(lambda message: self.statusBar().showMessage(f"Provider error: {message}", 6000))
        self.panel.scopeChanged.connect(lambda _scope: self._sync_editor_to_selection())
        self.panel.sortChanged.connect(lambda mode, _descending: self.act_manual.setChecked(mode is SortMode.MANUAL))

        if self.drag_controller is not None:
            self.drag_controller.filesImported.connect(self._on_files_imported)
            self.drag_controller.reorderRejected.connect(
                lambda: self.statusBar().showMessage("Choose Sort → Manual before reordering notes", 3500)
            )
            self.drag_controller.filesDropped.connect(
                lambda paths: self.statusBar().showMessage(f"Dropped {len(paths)} file(s) on the list", 3000)
            )

        # Drag notes from the panel onto Personal / Work / Inbox in the tree.
        self._tree_drop_filter = NoteDropFilter(
            self.navigation.viewport(),
            can_drop=lambda pos: self._tree_drop_target(pos) is not None,
        )
        self._tree_drop_filter.notesDropped.connect(self._move_dropped_notes)

    def _populate_navigation(self) -> None:
        self.navigation.clear()

        def section(text: str) -> QTreeWidgetItem:
            item = QTreeWidgetItem([text.upper()])
            font = item.font(0)
            font.setBold(True)
            font.setPointSize(max(8, font.pointSize() - 1))
            item.setFont(0, font)
            item.setForeground(0, self.palette().color(QPalette.ColorRole.PlaceholderText))
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.navigation.addTopLevelItem(item)
            return item

        def leaf(text: str, scope: Scope, parent: QTreeWidgetItem | None = None,
                 notebook_id: str | None = None, is_notebook: bool = False) -> QTreeWidgetItem:
            item = QTreeWidgetItem([text])
            item.setData(0, SCOPE_ROLE, scope)
            if is_notebook:
                item.setData(0, NOTEBOOK_ROLE, notebook_id)
                item.setData(0, HAS_NOTEBOOK_ROLE, True)
            if parent is None:
                self.navigation.addTopLevelItem(item)
            else:
                parent.addChild(item)
            return item

        section("Library")
        all_item = leaf("▣  All Notes", Scope.all())
        leaf("◷  Recent", Scope(ScopeKind.RECENT, None, "Recent"))
        leaf("★  Pinned", Scope(ScopeKind.PINNED, None, "Pinned"))

        notebooks = section("Notebooks")
        leaf("▤  Personal", Scope(ScopeKind.NOTEBOOK, "personal", "Personal"), notebooks,
             notebook_id="personal", is_notebook=True)
        leaf("▤  Work", Scope(ScopeKind.NOTEBOOK, "work", "Work"), notebooks,
             notebook_id="work", is_notebook=True)
        leaf("▤  Inbox", Scope(ScopeKind.NOTEBOOK, None, "Inbox"), notebooks,
             notebook_id=None, is_notebook=True)
        notebooks.setExpanded(True)

        tags = section("Tags")
        for tag in ("design", "engineering", "home", "ideas", "personal", "research", "travel", "work"):
            leaf(f"#  {tag}", Scope(ScopeKind.TAG, tag, f"Tag: {tag}"), tags)
        tags.setExpanded(True)

        section("System")
        leaf("▧  Archive", Scope(ScopeKind.ARCHIVE, None, "Archive"))
        leaf("⌫  Trash", Scope.trash())
        self.navigation.setCurrentItem(all_item)

    def _on_navigation_clicked(self, item: QTreeWidgetItem, _column: int) -> None:
        scope = item.data(0, SCOPE_ROLE)
        if isinstance(scope, Scope):
            self.panel.set_scope(scope)
            self._sync_editor_to_selection()

    def _tree_drop_target(self, pos) -> QTreeWidgetItem | None:
        item = self.navigation.itemAt(pos)
        if item is None or not item.data(0, HAS_NOTEBOOK_ROLE):
            return None
        return item

    def _move_dropped_notes(self, ids: list[str], pos) -> None:
        item = self._tree_drop_target(pos)
        if item is None or self.undo_controller is None:
            return
        notebook_id = item.data(0, NOTEBOOK_ROLE)
        try:
            self.undo_controller.provider.move_to_notebook(ids, notebook_id)
            self.panel.reload()
            self._sync_editor_to_selection()
            self.statusBar().showMessage(f"Moved {len(ids)} note(s) to {item.text(0).strip()}", 3500)
        except Exception as exc:  # host boundary: report provider errors instead of crashing the demo
            QMessageBox.warning(self, "Move failed", str(exc))

    # ---- note selection and host editor -------------------------------
    def _on_note_selected(self, note_id: str) -> None:
        if note_id:
            self._load_note(note_id)
        else:
            self._show_empty_editor()

    def _on_selection_changed(self, ids: list[str]) -> None:
        selection_replaces_editor = len(ids) != 1 or ids[0] != self._loaded_note_id
        if self._editor_dirty and selection_replaces_editor:
            self._save_current(silent=True)
        if len(ids) == 1:
            self._load_note(ids[0])
        elif len(ids) > 1:
            self._show_multi_selection(len(ids))
        else:
            self._show_empty_editor()
        self._update_action_states(len(ids))

    def _sync_editor_to_selection(self) -> None:
        ids = self.panel.selected_ids()
        if len(ids) == 1:
            self._load_note(ids[0])
        elif len(ids) > 1:
            self._show_multi_selection(len(ids))
        else:
            visible = self.panel.visible_ids()
            if visible:
                self.panel.select(visible[0])
            else:
                self._show_empty_editor()

    def _load_note(self, note_id: str) -> None:
        note = self.panel.note(note_id)
        if note is None:
            note = self._provider.get_note(note_id)
        if note is None:
            self._show_empty_editor()
            return
        if self._editor_dirty and self._loaded_note_id and self._loaded_note_id != note_id:
            # This is a host editor demo: silently persist the previous draft before
            # switching, avoiding accidental loss while keeping list selection fluid.
            self._save_current(silent=True)
            note = self.panel.note(note_id) or note

        self._loading_editor = True
        self._loaded_note_id = note_id
        self.editor_heading.setText(note.display_title)
        self.note_state.setText("LOCKED FLAG" if note.locked else "READY TO EDIT")
        self.editor_meta.setText(
            f"Created {note.created.astimezone().strftime('%d %b %Y, %H:%M')}   ·   "
            f"Modified {note.modified.astimezone().strftime('%d %b %Y, %H:%M')}   ·   "
            f"ID {note.id[:10]}"
        )
        self.title_edit.setText(note.title)
        self.title_edit.setPlaceholderText(f"Optional title — currently displayed as ‘{note.display_title}’")
        self.tags_edit.setText(", ".join(note.tags))
        self.body_edit.setPlainText(note.body)
        self._loading_editor = False
        self._editor_dirty = False
        self._set_editor_enabled(True, editable=not note.locked)
        self.editor_hint.setText(
            "This item is marked locked. The demo makes its editor read-only; this flag is not encryption."
            if note.locked else
            "Host-owned editor · Ctrl+S to save · Markdown is stored as plain text."
        )
        self._update_action_states(len(self.panel.selected_ids()))

    def _show_empty_editor(self) -> None:
        self._loading_editor = True
        self._loaded_note_id = None
        self.editor_heading.setText("Note editor")
        self.note_state.setText("NO SELECTION")
        self.editor_meta.setText("Select a note in the panel. Double-click or press Enter to activate it.")
        self.title_edit.clear()
        self.tags_edit.clear()
        self.body_edit.clear()
        self._loading_editor = False
        self._editor_dirty = False
        self._set_editor_enabled(False)
        self.editor_hint.setText("The panel only manages the list. The host application owns this editor.")

    def _show_multi_selection(self, count: int) -> None:
        self._loading_editor = True
        self._loaded_note_id = None
        self.editor_heading.setText(f"{count} notes selected")
        self.note_state.setText("BULK SELECTION")
        self.editor_meta.setText("Use the toolbar or right-click the list to run actions on the selected notes.")
        self.title_edit.clear()
        self.tags_edit.clear()
        self.body_edit.setPlainText("Multi-select supports Shift-click ranges, Cmd/Ctrl-click toggles, and Select All.\n\nTry Pin, Duplicate, Archive, Trash, or a host action from the context menu.")
        self._loading_editor = False
        self._editor_dirty = False
        self._set_editor_enabled(False)
        self.editor_hint.setText("Bulk action bar appears below the list when multiple notes are selected.")

    def _set_editor_enabled(self, enabled: bool, *, editable: bool = True) -> None:
        self.title_edit.setEnabled(enabled)
        self.tags_edit.setEnabled(enabled)
        self.body_edit.setEnabled(enabled)
        self.title_edit.setReadOnly(not editable)
        self.tags_edit.setReadOnly(not editable)
        self.body_edit.setReadOnly(not editable)
        self.save_button.setEnabled(enabled and editable and self._editor_dirty)
        if hasattr(self, "act_save"):
            self.act_save.setEnabled(enabled and editable and self._editor_dirty)

    def _mark_editor_dirty(self, *_args) -> None:
        if self._loading_editor or self._loaded_note_id is None:
            return
        current = self.panel.note(self._loaded_note_id) or self._provider.get_note(self._loaded_note_id)
        if current is None or current.locked:
            return
        tags = tuple(dict.fromkeys(t.strip() for t in self.tags_edit.text().split(",") if t.strip()))
        self._editor_dirty = (
            self.title_edit.text() != current.title
            or self.body_edit.toPlainText() != current.body
            or tags != current.tags
        )
        self.save_button.setEnabled(self._editor_dirty)
        self.act_save.setEnabled(self._editor_dirty)
        self.note_state.setText("UNSAVED CHANGES" if self._editor_dirty else "READY TO EDIT")

    def _save_current(self, *, silent: bool = False) -> None:
        if not self._loaded_note_id or not self._editor_dirty:
            return
        current = self.panel.note(self._loaded_note_id) or self._provider.get_note(self._loaded_note_id)
        if current is None or current.locked:
            return
        tags = tuple(dict.fromkeys(t.strip() for t in self.tags_edit.text().split(",") if t.strip()))
        updated = current.with_changes(
            title=self.title_edit.text().strip(),
            body=self.body_edit.toPlainText(),
            tags=tags,
        )
        try:
            writer = self.undo_controller.provider if self.undo_controller else self._provider
            saved = writer.update_note(updated)
            self.panel.update_note(saved)
            self._editor_dirty = False
            self._set_editor_enabled(True)
            self.note_state.setText("SAVED")
            self.editor_heading.setText(saved.display_title)
            self.editor_meta.setText(
                f"Modified {saved.modified.astimezone().strftime('%d %b %Y, %H:%M')}   ·   ID {saved.id[:10]}"
            )
            if not silent:
                self.statusBar().showMessage("Note saved to the demo SQLite database", 2500)
        except Exception as exc:  # provider is an external integration boundary
            QMessageBox.warning(self, "Could not save note", str(exc))

    def _refresh_current_note(self) -> None:
        if self._loaded_note_id:
            note = self.panel.note(self._loaded_note_id) or self._provider.get_note(self._loaded_note_id)
            if note is not None:
                if note.locked:
                    self.note_state.setText("LOCKED FLAG")
                    self._set_editor_enabled(True, editable=False)
                    self.editor_hint.setText(
                        "This item is marked locked. The demo makes its editor read-only; this flag is not encryption."
                    )
                else:
                    self._set_editor_enabled(True, editable=True)
                    self.note_state.setText("UNSAVED CHANGES" if self._editor_dirty else "READY TO EDIT")
                    self.editor_hint.setText(
                        "Host-owned editor · Ctrl+S to save · Markdown is stored as plain text."
                    )

    def _on_note_activated(self, note_id: str) -> None:
        note = self.panel.note(note_id)
        if note:
            self.statusBar().showMessage(f"Activated ‘{note.display_title}’ — host editor received noteActivated", 3000)
            self.body_edit.setFocus()

    # ---- host-side actions requested by the panel --------------------
    def _on_host_action(self, action: ActionId, ids: list[str]) -> None:
        if not ids:
            return
        if action is ActionId.MOVE:
            labels = ["Personal", "Work", "Inbox"]
            chosen, ok = QInputDialog.getItem(self, "Move notes", "Destination notebook:", labels, 1, False)
            if ok:
                notebook_id = {"Personal": "personal", "Work": "work", "Inbox": None}[chosen]
                self.undo_controller.provider.move_to_notebook(ids, notebook_id)
                self.panel.reload()
                self._sync_editor_to_selection()
                self.statusBar().showMessage(f"Moved {len(ids)} note(s) to {chosen}", 2500)
        elif action is ActionId.TAG:
            tag, ok = QInputDialog.getText(self, "Add tag", "Tag to add:")
            if ok and tag.strip():
                self._add_tag(ids, tag.strip())
        elif action is ActionId.EXPORT:
            self._export_markdown(ids)
        elif action is ActionId.COPY_LINK:
            links = "\n".join(f"notesidepanel://note/{note_id}" for note_id in ids)
            QApplication.clipboard().setText(links)
            self.statusBar().showMessage(f"Copied {len(ids)} note link(s)", 2500)
        elif action is ActionId.OPEN_NEW_WINDOW:
            self._open_detached_note(ids[0])
        elif action is ActionId.SHARE:
            QMessageBox.information(
                self, "Share requested",
                "The panel emitted ActionId.SHARE. A real host application would hand the selected notes to its sharing service here.",
            )
        else:
            QMessageBox.information(self, "Host action", f"The host received: {action.name}\nNotes: {', '.join(ids)}")

    def _add_tag(self, ids: Iterable[str], tag: str) -> None:
        changed = 0
        for note_id in ids:
            note = self._provider.get_note(note_id)
            if note is None or note.locked:
                continue
            tags = tuple(dict.fromkeys((*note.tags, tag)))
            self.undo_controller.provider.update_note(note.with_changes(tags=tags))
            changed += 1
        self.panel.reload()
        self._sync_editor_to_selection()
        self.statusBar().showMessage(f"Added ‘{tag}’ to {changed} note(s)", 2500)

    def _export_markdown(self, ids: Iterable[str]) -> None:
        notes = [self._provider.get_note(note_id) for note_id in ids]
        notes = [note for note in notes if note is not None and not note.locked]
        if not notes:
            QMessageBox.information(self, "Export", "Select at least one unlocked note to export.")
            return
        folder = QFileDialog.getExistingDirectory(self, "Choose export folder", str(Path.home() / "Desktop"))
        if not folder:
            return
        destination = Path(folder)
        written: list[str] = []
        for note in notes:
            stem = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", note.display_title).strip(" .")[:80] or "Untitled"
            path = destination / f"{stem}.md"
            suffix = 2
            while path.exists():
                path = destination / f"{stem} ({suffix}).md"
                suffix += 1
            body = note.body.rstrip()
            markdown = (f"# {note.title.strip()}\n\n" if note.title.strip() and not body.lstrip().startswith("# ") else "") + body + "\n"
            path.write_text(markdown, encoding="utf-8")
            written.append(path.name)
        self.statusBar().showMessage(f"Exported {len(written)} Markdown file(s) to {destination}", 5000)

    def _open_detached_note(self, note_id: str) -> None:
        note = self._provider.get_note(note_id)
        if note is None:
            return
        from PySide6.QtWidgets import QDialog, QDialogButtonBox

        dialog = QDialog(self)
        dialog.setWindowTitle(f"{note.display_title} — Detached preview")
        dialog.resize(560, 420)
        layout = QVBoxLayout(dialog)
        heading = QLabel(note.display_title, dialog)
        font = heading.font()
        font.setBold(True)
        font.setPointSize(font.pointSize() + 2)
        heading.setFont(font)
        layout.addWidget(heading)
        content = QPlainTextEdit(dialog)
        content.setReadOnly(True)
        content.setPlainText("*This note is locked.*" if note.locked else note.body)
        layout.addWidget(content, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=dialog)
        buttons.button(QDialogButtonBox.StandardButton.Close).clicked.connect(dialog.accept)
        layout.addWidget(buttons)
        dialog.show()
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)

    def _on_files_imported(self, ids: list[str]) -> None:
        self.statusBar().showMessage(f"Imported {len(ids)} text/Markdown file(s) as notes", 4000)
        if ids:
            self.panel.reload()
            self.panel.select(ids[0])

    # ---- options, toolbar, demo helpers -------------------------------
    def _change_options(self, **changes) -> None:
        self.panel.set_options(self.panel.options.with_changes(**changes))
        self.group_action.setChecked(self.panel.options.group_by_date)
        self.tags_action.setChecked(self.panel.options.show_tags)
        self.thumbnails_action.setChecked(self.panel.options.show_thumbnails)

    def _toggle_manual_sort(self, enabled: bool) -> None:
        mode = SortMode.MANUAL if enabled else SortMode.MODIFIED
        self.panel.set_options(self.panel.options.with_changes(
            default_sort=mode,
            sort_descending=not enabled,
            group_by_date=False if enabled else self.panel.options.group_by_date,
            pinned_first=False if enabled else True,
        ))
        self.group_action.setEnabled(not enabled)
        self.statusBar().showMessage(
            "Manual order enabled — drag rows to reorder" if enabled else "Sorted by modified date",
            3500,
        )

    def _toggle_density(self) -> None:
        from notesidepanel import Density
        density = Density.COMPACT if self.panel.options.density is Density.COMFORTABLE else Density.COMFORTABLE
        self._change_options(density=density)

    def _update_action_states(self, selection_count: int) -> None:
        has_selection = selection_count > 0
        for action in (self.act_pin, self.act_duplicate, self.act_archive, self.act_trash):
            action.setEnabled(has_selection)
        self.act_save.setEnabled(self._editor_dirty and bool(self._loaded_note_id))

    def _update_database_label(self) -> None:
        self.statusBar().showMessage(f"Demo database: {self._db_path}", 4500)

    def _show_usage_guide(self) -> None:
        QMessageBox.information(
            self,
            "NoteSidePanel demo guide",
            """Try these interactions:

• Search as you type; use the filter and sort buttons in the panel header.
• Select one note, Shift-select a range, or Cmd/Ctrl-click to multi-select.
• Right-click a note for pin, lock, rename, duplicate, move, tag, archive, trash and export actions.
• Press Space for Quick Look; F2 or double-click a title to rename.
• Use the bookmark button in the panel header for smart/saved searches.
• Choose Manual order, then drag rows to reorder them.
• Drag Markdown/text files onto the list to import; drag notes onto Personal, Work or Inbox to move them.
• Drag notes out of the list to export temporary Markdown files.
• Use Undo/Redo from the Edit menu or toolbar.
• Toggle date grouping, tag chips, thumbnails and density in View.
• Resize the panel using its right-edge handle; double-click the handle to reset width.

The demo uses a local SQLite database, so changes are retained between runs.""",
        )

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            "About NoteSidePanel",
            "NoteSidePanel is a modular PySide6 note-list panel.\n\n"
            "The panel owns list presentation and interaction. The host owns the note editor, database, sharing, encryption and synchronisation.\n\n"
            f"Demo database:\n{self._db_path}",
        )

    def _reset_database(self) -> None:
        answer = QMessageBox.question(
            self,
            "Reset demo database?",
            "This permanently removes the demo notes and replaces them with the original sample set. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer is not QMessageBox.StandardButton.Yes:
            return
        try:
            self.undo_controller.clear()
            scopes = (Scope.all(), Scope(ScopeKind.ARCHIVE, None, "Archive"), Scope.trash())
            ids = [note.id for scope in scopes for note in self._provider.list_notes(scope)]
            self._provider.purge_notes(ids)
            self._provider.add_many(build_demo_notes(self._data_dir))
            self.panel.set_query("")
            from notesidepanel.model import NoteFilters
            self.panel.set_filters(NoteFilters())
            self.panel.set_scope(Scope.all())
            self._populate_navigation()
            self._sync_editor_to_selection()
            self.statusBar().showMessage("Sample database reset", 3500)
        except Exception as exc:
            QMessageBox.warning(self, "Reset failed", str(exc))

    def closeEvent(self, event) -> None:
        try:
            if self._editor_dirty:
                self._save_current(silent=True)
            if self.undo_controller is not None:
                self.undo_controller.uninstall()
            self._provider.close()
        except Exception:
            pass
        super().closeEvent(event)


def main() -> int:
    app = QApplication(sys.argv)
    app.setOrganizationName("NoteSidePanel")
    app.setOrganizationDomain("local.notesidepanel.demo")
    app.setApplicationName("NoteSidePanelDemo")
    app.setQuitOnLastWindowClosed(True)

    window = NoteSidePanelDemo()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
