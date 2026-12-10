from __future__ import annotations

import os

# Must be set before Qt creates its application in headless CI.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
