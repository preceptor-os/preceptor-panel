"""QThread workers. UI thread never blocks on engine I/O."""

from __future__ import annotations

from PyQt6.QtCore import QThread, pyqtSignal

from preceptor_panel.runner import RunResult, run_argv


class ArgvWorker(QThread):
    finished_run = pyqtSignal(object)

    def __init__(self, argv: list[str], timeout_s: int, parent=None):
        super().__init__(parent)
        self.argv = list(argv)
        self.timeout_s = timeout_s

    def run(self) -> None:
        result: RunResult = run_argv(self.argv, self.timeout_s)
        self.finished_run.emit(result)
