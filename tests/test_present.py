"""Presentation helpers: columns stay on the finding model; UI formats detail and plans."""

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
from preceptor_panel.findings_i18n import PERF_PT, localize_finding
from preceptor_panel.i18n import STRINGS, t
from preceptor_panel.present import (
    format_finding_detail,
    render_drivers_plan,
    render_perf_plan,
    render_security_plan,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"
WINDOW_PY = UI_DIR / "preceptor_panel" / "window.py"
PERF_IDS = (
    "perf_profile",
    "perf_ram_zram",
    "perf_tmp_mount",
    "perf_thp",
    "perf_swappiness",
    "perf_power",
    "perf_cpu_governor",
    "perf_nvidia_pci",
    "perf_tmp_caches",
    "perf_wifi_band",
    "perf_idle_services",
    "perf_sysctl_conflicts",
    "perf_bios_age",
    "perf_thermal",
    "perf_helper",
)


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class PresentTests(unittest.TestCase):
    def test_fifteen_perf_ids_have_pt_overlay(self) -> None:
        self.assertEqual(set(PERF_PT), set(PERF_IDS))
        snap = adapt_perf(_load("perf-scan-templar.json"))
        by_id = {row.id: row for row in snap.findings}
        for check_id in PERF_IDS:
            row = by_id[check_id]
            pt = localize_finding(row, "pt")
            en = localize_finding(row, "en")
            self.assertEqual(en.title, row.title)
            self.assertEqual(en.recommendation, row.recommendation)
            self.assertNotEqual(pt.title, "")
            self.assertTrue(pt.recommendation)
            self.assertNotEqual(pt.recommendation, row.recommendation, check_id)
            if row.title != "vm.swappiness":
                self.assertNotEqual(pt.title, row.title, check_id)

    def test_cve_text_is_not_invented_on_locale_toggle(self) -> None:
        snap = adapt_cve(_load("cve-scan-templar.json"))
        row = snap.findings[0]
        self.assertEqual(localize_finding(row, "en").title, row.title)
        self.assertEqual(localize_finding(row, "pt").title, row.title)
        self.assertEqual(localize_finding(row, "en").recommendation, row.recommendation)

    def test_detail_is_blocked_without_raw_key_dump(self) -> None:
        snap = adapt_perf(_load("perf-scan-templar.json"))
        row = next(item for item in snap.findings if item.id == "perf_bios_age")
        text = format_finding_detail(localize_finding(row, "pt"), "pt")
        self.assertIn(localize_finding(row, "pt").title, text)
        self.assertIn("Evidência", text)
        self.assertIn("Recomendação", text)
        self.assertNotIn("id:", text)
        self.assertNotIn("status:", text)
        self.assertNotIn("severity:", text)
        self.assertNotIn("recommendation:", text)

    def test_plans_are_numbered_prose_not_key_dump(self) -> None:
        cve = _load("cve-scan-templar.json")["update_plan"]
        perf = _load("perf-scan-templar.json")["plan"]
        drivers = _load("drivers-plan-templar.json")["plan"]
        cve_txt = render_security_plan(cve, "pt")
        perf_txt = render_perf_plan(perf, "en")
        drv_txt = render_drivers_plan(drivers, "pt")
        self.assertNotIn("helper_installed:", cve_txt)
        self.assertNotIn("helper_trusted:", perf_txt)
        self.assertNotIn("full_upgrade_required:", drv_txt)
        self.assertIn("1.", perf_txt)
        self.assertIn("1.", drv_txt)
        self.assertTrue(any(line[:1].isdigit() for line in cve_txt.splitlines()))

    def test_default_locale_is_pt_and_scan_all_is_secondary(self) -> None:
        source = WINDOW_PY.read_text(encoding="utf-8")
        self.assertIn('self.locale = "pt"', source)
        self.assertIn('self.scan_all_btn = QPushButton()', source)
        self.assertNotIn('self.scan_all_btn.setObjectName("PrimaryBtn")', source)
        self.assertIn("apply_cancelled", source)
        self.assertIn("F5", source)
        self.assertIn("Ctrl+L", source)
        self.assertEqual(t("pt", "apply_cancelled"), "Aplicação cancelada.")
        self.assertEqual(t("en", "apply_cancelled"), "Apply cancelled.")
        self.assertEqual(STRINGS["pt"]["title_overview"], "Visão geral")
        self.assertEqual(STRINGS["en"]["col_finding"], "Finding")

    def test_table_visible_columns_drop_id_and_detail(self) -> None:
        source = WINDOW_PY.read_text(encoding="utf-8")
        self.assertIn('t(locale, "col_finding")', source)
        self.assertNotIn('t(locale, "col_id")', source)
        self.assertNotIn('t(locale, "col_detail")', source)
        self.assertIn("cols = 5 if show_module else 4", source)


if __name__ == "__main__":
    unittest.main()
