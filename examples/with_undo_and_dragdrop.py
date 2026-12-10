"""Optional undo, saved-search, Quick Look and drag/drop demonstration."""
from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMainWindow, QTreeWidget, QTreeWidgetItem, QWidget, QHBoxLayout

from notesidepanel import NoteSidePanel, PanelOptions, SortMode
from notesidepanel.adapters import MemoryProvider, demo_notes
from notesidepanel.features import install_all
from notesidepanel.features.drag_drop import NoteDropFilter
from notesidepanel.features.saved_searches import default_smart_filters, install as install_saved_searches


def main() -> int:
    app = QApplication(sys.argv)
    app.setOrganizationName("NoteSidePanel")
    app.setApplicationName("Feature Demo")

    provider = MemoryProvider(demo_notes())
    panel = NoteSidePanel(
        provider,
        PanelOptions(default_sort=SortMode.MANUAL, show_tags=True, settings_key="features"),
    )
    controllers = install_all(panel, saved_searches=False, thumbnails=False)
    saved = install_saved_searches(panel, builtins=default_smart_filters())

    tree = QTreeWidget()
    tree.setHeaderLabel("Notebooks")
    for name, notebook_id in (("Personal", "personal"), ("Work", "work"), ("Inbox", None)):
        item = QTreeWidgetItem([name])
        item.setData(0, Qt.ItemDataRole.UserRole, notebook_id)
        tree.addTopLevelItem(item)
    tree.expandAll()

    def move_to_tree(ids, pos) -> None:
        item = tree.itemAt(pos)
        if item is None:
            return
        notebook_id = item.data(0, Qt.ItemDataRole.UserRole)
        controllers["undo"].provider.move_to_notebook(ids, notebook_id)
        panel.reload()

    drop_filter = NoteDropFilter(tree.viewport(), can_drop=lambda pos: tree.itemAt(pos) is not None)
    drop_filter.notesDropped.connect(move_to_tree)

    content = QWidget()
    layout = QHBoxLayout(content)
    layout.setContentsMargins(8, 8, 8, 8)
    layout.addWidget(tree, 1)
    layout.addWidget(panel, 2)
    window = QMainWindow()
    window.setCentralWidget(content)
    window.setWindowTitle("NoteSidePanel — Optional Features")
    window.resize(760, 650)
    window.show()
    # Keep references alive for the lifetime of the window.
    window._notesidepanel_drop_filter = drop_filter
    window._notesidepanel_saved_searches = saved
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
