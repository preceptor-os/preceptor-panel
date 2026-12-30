"""QApplication entry: stylesheet, locale, main window."""

from __future__ import annotations

import sys

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from preceptor_panel.theme import STYLESHEET, logo_path
from preceptor_panel.window import PanelWindow


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv if argv is None else argv)
    if any(flag in {"-h", "--help"} for flag in args[1:]):
        sys.stdout.write("Usage: preceptor-panel\n")
        return 0
    app = QApplication(args)
    app.setApplicationName("preceptor-panel")
    app.setOrganizationName("Preceptor OS")
    app.setStyleSheet(STYLESHEET)
    icon = logo_path()
    if icon is not None:
        app.setWindowIcon(QIcon(str(icon)))
    window = PanelWindow()
    window.show()
    return app.exec()
