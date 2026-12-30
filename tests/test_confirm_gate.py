"""Cancel / default No must not dispatch mutate argv. No display, no real apply."""

from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

UI_DIR = Path(__file__).resolve().parents[1] / "ui"
if str(UI_DIR) not in sys.path:
    sys.path.insert(0, str(UI_DIR))

from preceptor_panel.confirm import gated_mutate_argv, mutate_argv_after_confirm
from preceptor_panel.contracts import drivers_apply_argv, perf_apply_argv, perf_revert_argv

WINDOW_PY = UI_DIR / "preceptor_panel" / "window.py"


class ConfirmGateTests(unittest.TestCase):
    def test_cancel_or_default_no_returns_no_mutate_argv(self) -> None:
        apply_argv = perf_apply_argv("/opt/preceptor-perf-center")
        revert_argv = perf_revert_argv("/opt/preceptor-perf-center")
        drivers_argv = drivers_apply_argv("/opt/preceptor-drivers")
        dispatched: list[list[str]] = []

        def cancel() -> bool:
            return False

        for argv in (apply_argv, revert_argv, drivers_argv):
            gated = gated_mutate_argv(cancel, argv)
            self.assertIsNone(gated)
            if gated is not None:
                dispatched.append(gated)
            self.assertIsNone(mutate_argv_after_confirm(False, argv))
        self.assertEqual(dispatched, [])

    def test_explicit_yes_keeps_locked_argv(self) -> None:
        argv = perf_apply_argv("/opt/preceptor-perf-center")
        self.assertEqual(mutate_argv_after_confirm(True, argv), argv)
        self.assertEqual(gated_mutate_argv(lambda: True, argv), argv)

    def test_confirm_dialogs_default_to_no(self) -> None:
        tree = ast.parse(WINDOW_PY.read_text(encoding="utf-8"))
        ask = None
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == "PanelWindow":
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name == "_ask_confirm":
                        ask = item
        self.assertIsNotNone(ask)
        default_no = False
        for call in ast.walk(ask):
            if not isinstance(call, ast.Call):
                continue
            func = call.func
            if isinstance(func, ast.Attribute) and func.attr == "question":
                for arg in call.args:
                    if (
                        isinstance(arg, ast.Attribute)
                        and arg.attr == "No"
                        and isinstance(arg.value, ast.Attribute)
                        and arg.value.attr == "StandardButton"
                    ):
                        default_no = True
        self.assertTrue(default_no, "QMessageBox.question must pass defaultButton=No")

        source = WINDOW_PY.read_text(encoding="utf-8")
        for method in ("confirm_perf_apply", "confirm_perf_revert", "confirm_drivers_apply"):
            self.assertIn(f"def {method}", source)
            self.assertIn("gated_mutate_argv", source)
        self.assertIn("self._ask_confirm", source)


class RunnerTimeoutTests(unittest.TestCase):
    def test_timeout_kills_process_group(self) -> None:
        from preceptor_panel.runner import run_argv

        result = run_argv(
            [
                sys.executable,
                "-c",
                "import subprocess, time; subprocess.Popen(['sleep', '30']); time.sleep(30)",
            ],
            timeout_s=1,
        )
        self.assertTrue(result.timed_out)
        self.assertEqual(result.returncode, 124)


if __name__ == "__main__":
    unittest.main()
