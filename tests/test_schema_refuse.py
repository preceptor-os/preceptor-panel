"""Schema refuse is fail-closed. No display required."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

UI_DIR = Path(__file__).resolve().parents[1] / "ui"
if str(UI_DIR) not in sys.path:
    sys.path.insert(0, str(UI_DIR))

from preceptor_panel.adapters.cve import adapt_cve
from preceptor_panel.adapters.drivers import adapt_drivers
from preceptor_panel.adapters.perf import adapt_perf
from preceptor_panel.decode import parse_drivers_apply, parse_json_objects
from preceptor_panel.model import SchemaError

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class SchemaRefuseTests(unittest.TestCase):
    def test_cve_accepts_string_schema(self) -> None:
        snap = adapt_cve(_load("cve-scan-templar.json"))
        self.assertTrue(snap.ok)
        self.assertEqual(snap.gate, "BLOQUEADO")

    def test_cve_refuses_wrong_string(self) -> None:
        data = _load("cve-scan-templar.json")
        data["schema_version"] = "2.0.0"
        with self.assertRaises(SchemaError):
            adapt_cve(data)

    def test_cve_refuses_numeric_schema(self) -> None:
        data = _load("cve-scan-templar.json")
        data["schema_version"] = 1
        with self.assertRaises(SchemaError):
            adapt_cve(data)

    def test_perf_accepts_string_schema(self) -> None:
        snap = adapt_perf(_load("perf-scan-templar.json"), scan=True)
        self.assertTrue(snap.ok)
        self.assertEqual(snap.gate, "ATENCAO")

    def test_perf_refuses_wrong_string(self) -> None:
        data = _load("perf-scan-templar.json")
        data["schema_version"] = "1.0.1"
        with self.assertRaises(SchemaError):
            adapt_perf(data)

    def test_perf_refuses_read_only_false(self) -> None:
        data = _load("perf-scan-templar.json")
        data["read_only"] = False
        with self.assertRaises(SchemaError):
            adapt_perf(data, scan=True)

    def test_drivers_accepts_integer_schema(self) -> None:
        snap = adapt_drivers(_load("drivers-scan-templar.json"))
        self.assertTrue(snap.ok)
        self.assertEqual(snap.kpis.get("status"), "WARN")

    def test_drivers_refuses_string_one(self) -> None:
        data = _load("drivers-scan-templar.json")
        data["schema_version"] = "1"
        with self.assertRaises(SchemaError):
            adapt_drivers(data)

    def test_drivers_refuses_string_semver(self) -> None:
        data = _load("drivers-scan-templar.json")
        data["schema_version"] = "1.0.0"
        with self.assertRaises(SchemaError):
            adapt_drivers(data)

    def test_drivers_refuses_bool(self) -> None:
        data = _load("drivers-scan-templar.json")
        data["schema_version"] = True
        with self.assertRaises(SchemaError):
            adapt_drivers(data)

    def test_cve_refuses_non_object_finding(self) -> None:
        data = _load("cve-scan-templar.json")
        data["findings"] = list(data["findings"]) + ["not-an-object"]
        with self.assertRaises(SchemaError):
            adapt_cve(data)

    def test_perf_refuses_non_object_finding(self) -> None:
        data = _load("perf-scan-templar.json")
        data["findings"] = list(data["findings"]) + [None]
        with self.assertRaises(SchemaError):
            adapt_perf(data)

    def test_drivers_refuses_non_object_finding(self) -> None:
        data = _load("drivers-scan-templar.json")
        data["findings"] = list(data["findings"]) + ["bad"]
        with self.assertRaises(SchemaError):
            adapt_drivers(data)

    def test_drivers_apply_dual_json(self) -> None:
        raw = (FIXTURES / "drivers-apply-dual-templar.json").read_text(encoding="utf-8")
        objects = parse_json_objects(raw)
        self.assertGreaterEqual(len(objects), 2)
        plan, report = parse_drivers_apply(raw)
        self.assertIsNotNone(plan)
        self.assertEqual(plan.get("command"), "drivers-plan")
        self.assertEqual(report.get("command"), "drivers-apply")
        adapt_drivers(report)


if __name__ == "__main__":
    unittest.main()
