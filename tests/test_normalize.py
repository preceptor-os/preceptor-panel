"""Normalize engine findings into PanelFinding rows. No display required."""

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
from preceptor_panel.contracts import (
    cve_scan_argv,
    drivers_apply_argv,
    drivers_lookup_argv,
    drivers_plan_argv,
    drivers_scan_argv,
    perf_apply_argv,
    perf_scan_argv,
)
from preceptor_panel.normalize import aggregate_gate, overview_findings, sort_findings
from preceptor_panel.resolve import contains_rfc1918, looks_like_url, validate_env_engine

FIXTURES = Path(__file__).resolve().parent / "fixtures"
COLUMNS = ("module", "id", "status", "severity", "title", "detail", "recommendation")


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class NormalizeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cve = adapt_cve(_load("cve-scan-templar.json"))
        self.perf = adapt_perf(_load("perf-scan-templar.json"))
        self.drivers = adapt_drivers(_load("drivers-scan-templar.json"))

    def test_columns_present_for_every_row(self) -> None:
        for snap in (self.cve, self.perf, self.drivers):
            self.assertTrue(snap.findings)
            for row in snap.findings:
                payload = row.as_row()
                for col in COLUMNS:
                    self.assertIn(col, payload)
                    self.assertIsInstance(payload[col], str)

    def test_cve_critical_kev_maps_to_fail(self) -> None:
        by_id = {row.id: row for row in self.cve.findings}
        legado = by_id["ELEC-EOL-ANTIGRAVITY-IDE--LEGADO"]
        self.assertEqual(legado.module, "security")
        self.assertEqual(legado.status, "FAIL")
        self.assertEqual(legado.severity, "CRITICAL")
        cursor = by_id["ELEC-EOL-CURSOR-BIN--ELECTRON40"]
        self.assertEqual(cursor.status, "FAIL")
        self.assertEqual(self.cve.kpis["critical_count"], 2)
        self.assertEqual(self.cve.kpis["kev_count"], 2)

    def test_cve_health_runtime_systemd_is_fail(self) -> None:
        by_id = {row.id: row for row in self.cve.findings}
        health = by_id["runtime-systemd"]
        self.assertEqual(health.status, "FAIL")
        self.assertEqual(health.severity, "HIGH")
        self.assertEqual(health.title, "Serviços Systemd (System + User)")

    def test_cve_medium_maps_to_warn(self) -> None:
        by_id = {row.id: row for row in self.cve.findings}
        row = by_id["ARCH-AVG-1420"]
        self.assertEqual(row.status, "WARN")
        self.assertEqual(row.severity, "MEDIUM")

    def test_perf_keeps_engine_status(self) -> None:
        by_id = {row.id: row for row in self.perf.findings}
        self.assertEqual(len(self.perf.findings), 15)
        gov = by_id["perf_cpu_governor"]
        self.assertEqual(gov.status, "WARN")
        self.assertEqual(gov.severity, "MEDIUM")
        self.assertEqual(gov.module, "performance")
        self.assertTrue(gov.recommendation)

    def test_drivers_title_is_id_and_warn_maps(self) -> None:
        by_id = {row.id: row for row in self.drivers.findings}
        row = by_id["pam_fingerprint_unwired"]
        self.assertEqual(row.module, "drivers")
        self.assertEqual(row.status, "WARN")
        self.assertEqual(row.severity, "MEDIUM")
        self.assertEqual(row.title, "pam_fingerprint_unwired")
        self.assertTrue(row.detail)
        self.assertEqual(self.drivers.gate, "ATENCAO")

    def test_overview_gate_is_bloqueado_on_templar(self) -> None:
        snaps = {
            "security": self.cve,
            "performance": self.perf,
            "drivers": self.drivers,
        }
        self.assertEqual(aggregate_gate(snaps), "BLOQUEADO")
        rows = overview_findings(snaps)
        self.assertGreaterEqual(len(rows), 9 + 15 + 13)
        ordered = sort_findings(rows)
        self.assertEqual(ordered[0].status, "FAIL")

    def test_aggregate_gate_missing_module_is_at_least_parcial(self) -> None:
        from preceptor_panel.model import ModuleSnapshot

        limpo = ModuleSnapshot(module="security", schema_ok=True, gate="LIMPO")
        snaps = {
            "security": limpo,
            "performance": ModuleSnapshot(module="performance", schema_ok=True, gate="LIMPO"),
            "drivers": None,
        }
        self.assertEqual(aggregate_gate(snaps), "PARCIAL")
        failed = ModuleSnapshot(
            module="drivers",
            schema_ok=False,
            gate="LIMPO",
            error="schema refused",
        )
        snaps["drivers"] = failed
        self.assertEqual(aggregate_gate(snaps), "PARCIAL")
        snaps["security"] = ModuleSnapshot(module="security", schema_ok=True, gate="BLOQUEADO")
        self.assertEqual(aggregate_gate(snaps), "BLOQUEADO")

    def test_locked_scan_and_apply_argv(self) -> None:
        self.assertEqual(cve_scan_argv("/usr/bin/preceptor-cve-center"), [
            "/usr/bin/preceptor-cve-center",
            "scan",
            "--json",
        ])
        self.assertEqual(perf_scan_argv("/usr/bin/preceptor-perf-center"), [
            "/usr/bin/preceptor-perf-center",
            "scan",
            "--json",
        ])
        self.assertEqual(drivers_scan_argv("/usr/bin/preceptor-drivers"), [
            "/usr/bin/preceptor-drivers",
            "--offline",
            "--json",
            "scan",
        ])
        self.assertEqual(drivers_scan_argv("/usr/bin/preceptor-drivers", "pt"), [
            "/usr/bin/preceptor-drivers",
            "--offline",
            "--json",
            "--lang",
            "pt",
            "scan",
        ])
        self.assertEqual(drivers_lookup_argv("/usr/bin/preceptor-drivers", "pt"), [
            "/usr/bin/preceptor-drivers",
            "--offline",
            "--json",
            "--lang",
            "pt",
            "lookup",
        ])
        self.assertEqual(drivers_plan_argv("/usr/bin/preceptor-drivers", "en"), [
            "/usr/bin/preceptor-drivers",
            "--offline",
            "--json",
            "--lang",
            "en",
            "plan",
        ])
        self.assertEqual(perf_apply_argv("/opt/perf"), ["/opt/perf", "apply", "--confirm"])
        self.assertEqual(
            drivers_apply_argv("/opt/drivers"),
            ["/opt/drivers", "--offline", "--json", "apply", "--yes"],
        )
        self.assertEqual(
            drivers_apply_argv("/opt/drivers", "pt"),
            ["/opt/drivers", "--offline", "--json", "--lang", "pt", "apply", "--yes"],
        )

    def test_resolver_rejects_url_and_rfc1918(self) -> None:
        self.assertTrue(looks_like_url("https://example.invalid/engine"))
        rfc1918_sample = ".".join(("10", "1", "2", "3"))
        self.assertTrue(contains_rfc1918("engine-at-" + rfc1918_sample))
        self.assertIsNone(validate_env_engine("https://example.invalid/bin"))
        self.assertIsNone(validate_env_engine("relative/bin"))


if __name__ == "__main__":
    unittest.main()
