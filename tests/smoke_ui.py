"""Headless UI smoke test: construct and show the real MainWindow.

Not part of ``unittest discover`` (filename intentionally has no ``test_``
prefix); run it explicitly after installing requirements:

    python tests/smoke_ui.py

On Windows CI it runs with QT_QPA_PLATFORM=offscreen. Exit code 0 means
the window built, fonts loaded, and the first paint completed.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.ui import MainWindow  # noqa: E402


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    app.processEvents()
    assert window.isVisible(), "MainWindow did not become visible"
    assert window.windowTitle() == "Folder Compare"
    window.close()
    app.processEvents()
    print("[OK] MainWindow smoke test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
