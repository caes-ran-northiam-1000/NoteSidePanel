"""Minimal NoteSidePanel demo: python examples/minimal.py"""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMainWindow

from notesidepanel import NoteSidePanel, PanelOptions
from notesidepanel.adapters import MemoryProvider, demo_notes


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("NoteSidePanel Demo")
    window = QMainWindow()
    provider = MemoryProvider(demo_notes())
    panel = NoteSidePanel(provider, PanelOptions(show_tags=True, settings_key="demo-panel"))
    panel.noteActivated.connect(lambda note_id: print("Open in host editor:", note_id))
    panel.actionRequested.connect(lambda action, ids: print("Host action:", action.name, ids))
    window.setCentralWidget(panel)
    window.setWindowTitle("NoteSidePanel — Minimal Demo")
    window.resize(390, 680)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
