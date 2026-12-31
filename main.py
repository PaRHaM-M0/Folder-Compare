"""Folder Compare — entry point."""

import sys

from PySide6.QtWidgets import QApplication

from app import __version__
from app.ui import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Folder Compare")
    app.setOrganizationName("FolderCompare")
    # Single source of truth: app.__version__ (kept in sync by
    # scripts/bump_version.py). Do not hard-code the version here.
    app.setApplicationVersion(__version__)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
