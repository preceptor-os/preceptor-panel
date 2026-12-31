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

    def test_cve_en_overlay_hides_portuguese_finding_text(self) -> None:
        snap = adapt_cve(_load("cve-scan-templar.json"))
        row = snap.findings[0]
        en = localize_finding(row, "en")
        pt = localize_finding(row, "pt")
        en_blob = " ".join([en.title, en.recommendation, en.detail])
        pt_blob = " ".join([pt.title, pt.recommendation, pt.detail])
        for token in ("legado", "Remover /opt/antigravity-ide", "motor Electron EOL", "exposto"):
            self.assertNotIn(token, en_blob)
        self.assertIn("legado", pt_blob)
        self.assertIn("Remover /opt/antigravity-ide", pt.recommendation)
        self.assertIn("motor Electron EOL", pt.title)
        self.assertIn("exposto", pt.title)

    def test_perf_en_keeps_engine_text_and_pt_overlays(self) -> None:
        snap = adapt_perf(_load("perf-scan-templar.json"))
        row = next(item for item in snap.findings if item.id == "perf_bios_age")
        en = localize_finding(row, "en")
        pt = localize_finding(row, "pt")
        self.assertEqual(en.title, row.title)
        self.assertEqual(en.recommendation, row.recommendation)
        self.assertEqual(en.detail, row.detail)
        self.assertNotEqual(pt.title, row.title)
        self.assertNotEqual(pt.recommendation, row.recommendation)

    def test_drivers_pt_fixture_overlays_to_english(self) -> None:
        snap = adapt_drivers(_load("drivers-scan-templar.json"))
        for row in snap.findings:
            en = localize_finding(row, "en")
            blob = " ".join([en.title, en.detail, en.recommendation])
            self.assertNotIn("enumerado", blob)
            self.assertNotIn("presente", blob)
            self.assertNotIn("ausente neste host", blob)

    def test_cve_plan_en_hides_portuguese_steps(self) -> None:
        plan = {
            "helper_installed": True,
            "full_upgrade_required": True,
            "reboot_recommended": True,
            "warning_note": (
                "Este lote inclui pacotes críticos de boot/GPU. O plano protege /boot, "
                "valida DKMS + initramfs e nunca força reboot automático."
            ),
            "steps": [
                "1. Backup preventivo de /boot/vmlinuz-linux-cachyos e initramfs em /boot/backup-pre-update/",
                "2. Full upgrade transacional `pacman -Syu` (18 pacote(s); snap-pac tira snapshot Btrfs pre/post automaticamente)",
                "3. Validar compilação DKMS (`dkms status`) para todos os kernels e regenerar GRUB (`preceptor-grub-brand --sync`)",
                "4. Validar integridade (`pacman -Qk` / 0 erros) — SEM forçar reboot automático",
            ],
            "safe_command": "pkexec /usr/local/libexec/preceptor-update-apply",
        }
        en = render_security_plan(plan, "en")
        pt = render_security_plan(plan, "pt")
        self.assertNotIn("Backup preventivo", en)
        self.assertNotIn("nunca força reboot", en)
        self.assertIn("Backup preventivo", pt)
        self.assertIn("nunca força reboot", pt)
        fixture = render_security_plan(_load("cve-scan-templar.json")["update_plan"], "en")
        self.assertNotIn("Backup preventivo", fixture)
        self.assertNotIn("nunca força reboot", fixture)
        self.assertNotIn("tira snapshot", fixture)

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
