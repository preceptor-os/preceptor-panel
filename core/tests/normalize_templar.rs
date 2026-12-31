mod common;

use preceptor_panel_core::model::ModuleScan;
use preceptor_panel_core::normalize::sort_findings;
use preceptor_panel_core::resolve::{cve_scan_argv, drivers_scan_argv, perf_scan_argv};
use preceptor_panel_core::snapshot::build_snapshot;
use std::path::Path;

use common::{empty_hidden, templar_scans};

fn by_id<'a>(scan: &'a ModuleScan, id: &str) -> &'a preceptor_panel_core::Finding {
    scan.findings
        .iter()
        .find(|row| row.id == id)
        .unwrap_or_else(|| panic!("missing {id}"))
}

#[test]
fn columns_present_for_every_row() {
    let (cve, perf, drivers) = templar_scans();
    for snap in [&cve, &perf, &drivers] {
        assert!(!snap.findings.is_empty());
        for row in &snap.findings {
            assert!(!row.module.is_empty());
            assert!(!row.status.is_empty());
            assert!(!row.severity.is_empty());
        }
    }
}

#[test]
fn cve_critical_kev_maps_to_fail() {
    let (cve, _, _) = templar_scans();
    let legado = by_id(&cve, "ELEC-EOL-ANTIGRAVITY-IDE--LEGADO");
    assert_eq!(legado.module, "security");
    assert_eq!(legado.status, "FAIL");
    assert_eq!(legado.severity, "CRITICAL");
    let cursor = by_id(&cve, "ELEC-EOL-CURSOR-BIN--ELECTRON40");
    assert_eq!(cursor.status, "FAIL");
    assert_eq!(cve.critical_count, 2);
    assert_eq!(cve.kev_count, 2);
}

#[test]
fn cve_health_runtime_systemd_is_fail() {
    let (cve, _, _) = templar_scans();
    let health = by_id(&cve, "runtime-systemd");
    assert_eq!(health.status, "FAIL");
    assert_eq!(health.severity, "HIGH");
    assert_eq!(health.title, "Serviços Systemd (System + User)");
}

#[test]
fn cve_medium_maps_to_warn() {
    let (cve, _, _) = templar_scans();
    let row = by_id(&cve, "ARCH-AVG-1420");
    assert_eq!(row.status, "WARN");
    assert_eq!(row.severity, "MEDIUM");
}

#[test]
fn perf_keeps_engine_status() {
    let (_, perf, _) = templar_scans();
    assert_eq!(perf.findings.len(), 15);
    let gov = by_id(&perf, "perf_cpu_governor");
    assert_eq!(gov.status, "WARN");
    assert_eq!(gov.severity, "MEDIUM");
    assert_eq!(gov.module, "performance");
    assert!(!gov.recommendation.is_empty());
}

#[test]
fn drivers_title_is_id_and_warn_maps() {
    let (_, _, drivers) = templar_scans();
    let row = by_id(&drivers, "pam_fingerprint_unwired");
    assert_eq!(row.module, "drivers");
    assert_eq!(row.status, "WARN");
    assert_eq!(row.severity, "MEDIUM");
    assert_eq!(row.title, "pam_fingerprint_unwired");
    assert!(!row.detail.is_empty());
    assert_eq!(drivers.engine_gate, "ATENCAO");
}

#[test]
fn overview_gate_is_bloqueado_on_templar() {
    let (cve, perf, drivers) = templar_scans();
    let snap = build_snapshot(cve, perf, drivers, &empty_hidden(), "pt");
    assert_eq!(snap.gate, "BLOQUEADO");
    assert!(snap.findings.len() >= 9 + 15 + 13);
    let mut ordered = snap.findings.clone();
    sort_findings(&mut ordered);
    assert_eq!(ordered[0].status, "FAIL");
}

#[test]
fn missing_module_is_at_least_parcial() {
    let limpo = ModuleScan {
        module: "security".into(),
        ok: true,
        engine_gate: "LIMPO".into(),
        findings: vec![],
        plan: serde_json::json!({}),
        raw: serde_json::json!({}),
        error: None,
        critical_count: 0,
        kev_count: 0,
    };
    let mut perf = limpo.clone();
    perf.module = "performance".into();
    let missing = ModuleScan::failed("drivers", "missing");
    let snap = build_snapshot(limpo.clone(), perf.clone(), missing, &empty_hidden(), "en");
    assert_eq!(snap.gate, "PARCIAL");

    let mut blocked = limpo;
    blocked.findings.push(preceptor_panel_core::Finding {
        module: "security".into(),
        id: "x".into(),
        status: "FAIL".into(),
        severity: "HIGH".into(),
        title: "x".into(),
        detail: String::new(),
        recommendation: String::new(),
        hidden: false,
        reason: String::new(),
        reason_label: String::new(),
        is_kev: false,
    });
    let snap = build_snapshot(
        blocked,
        perf,
        ModuleScan::failed("drivers", "schema refused"),
        &empty_hidden(),
        "en",
    );
    assert_eq!(snap.gate, "BLOQUEADO");
}

#[test]
fn locked_scan_argv() {
    assert_eq!(
        cve_scan_argv(Path::new("/usr/bin/preceptor-cve-center")),
        vec![
            "/usr/bin/preceptor-cve-center".to_string(),
            "scan".to_string(),
            "--json".to_string()
        ]
    );
    assert_eq!(
        perf_scan_argv(Path::new("/usr/bin/preceptor-perf-center")),
        vec![
            "/usr/bin/preceptor-perf-center".to_string(),
            "scan".to_string(),
            "--json".to_string()
        ]
    );
    assert_eq!(
        drivers_scan_argv(Path::new("/usr/bin/preceptor-drivers"), "pt"),
        vec![
            "/usr/bin/preceptor-drivers".to_string(),
            "--offline".to_string(),
            "--json".to_string(),
            "--lang".to_string(),
            "pt".to_string(),
            "scan".to_string()
        ]
    );
}
