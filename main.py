"""Application entry point for NetSight."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from netsight.gui.main_window import MainWindow
from netsight.logging_config.logger import configure_logging


def main() -> int:
    """Start the Qt application and open the main window."""
    configure_logging()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
