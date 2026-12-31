mod common;

use preceptor_panel_core::model::{HiddenEntry, HiddenFile};
use preceptor_panel_core::snapshot::build_snapshot;

use common::{empty_hidden, templar_scans};

fn hide_ids(pairs: &[(&str, &str)]) -> HiddenFile {
    HiddenFile {
        hidden: pairs
            .iter()
            .map(|(module, id)| HiddenEntry {
                module: (*module).to_string(),
                id: (*id).to_string(),
                reason: "vendor_wait".to_string(),
            })
            .collect(),
    }
}

#[test]
fn hide_removes_finding_from_kpis_and_gate() {
    let (cve, perf, drivers) = templar_scans();
    let baseline = build_snapshot(cve.clone(), perf.clone(), drivers.clone(), &empty_hidden(), "pt");
    assert_eq!(baseline.gate, "BLOQUEADO");
    assert!(baseline.kpis.fail > 0);

    let fail_ids: Vec<(String, String)> = baseline
        .findings
        .iter()
        .filter(|row| row.status == "FAIL")
        .map(|row| (row.module.clone(), row.id.clone()))
        .collect();
    assert!(!fail_ids.is_empty());

    let hidden = HiddenFile {
        hidden: fail_ids
            .iter()
            .map(|(module, id)| HiddenEntry {
                module: module.clone(),
                id: id.clone(),
                reason: "vendor_wait".to_string(),
            })
            .collect(),
    };
    let snap = build_snapshot(cve, perf, drivers, &hidden, "pt");
    assert_eq!(snap.kpis.fail, 0);
    assert_eq!(snap.kpis.hidden, fail_ids.len() as u32);
    assert_ne!(snap.gate, "BLOQUEADO");
    for (module, id) in &fail_ids {
        assert!(
            snap.findings
                .iter()
                .all(|row| !(row.module == *module && row.id == *id)),
            "hidden finding still active: {module}/{id}"
        );
        let hidden_row = snap
            .hidden
            .iter()
            .find(|row| row.module == *module && row.id == *id)
            .unwrap_or_else(|| panic!("missing hidden {module}/{id}"));
        assert_eq!(hidden_row.reason, "vendor_wait");
        assert_eq!(hidden_row.reason_label, "Aguardando atualização do fabricante");
        assert!(hidden_row.hidden);
    }
}

#[test]
fn hide_one_fail_drops_fail_kpi() {
    let (cve, perf, drivers) = templar_scans();
    let baseline = build_snapshot(cve.clone(), perf.clone(), drivers.clone(), &empty_hidden(), "en");
    let hidden = hide_ids(&[("security", "ELEC-EOL-ANTIGRAVITY-IDE--LEGADO")]);
    let snap = build_snapshot(cve, perf, drivers, &hidden, "en");
    assert_eq!(snap.kpis.fail, baseline.kpis.fail - 1);
    assert_eq!(snap.kpis.hidden, 1);
    assert!(snap.kpis.critical < baseline.kpis.critical);
    assert!(snap
        .findings
        .iter()
        .all(|row| row.id != "ELEC-EOL-ANTIGRAVITY-IDE--LEGADO"));
    let row = snap
        .hidden
        .iter()
        .find(|row| row.id == "ELEC-EOL-ANTIGRAVITY-IDE--LEGADO")
        .expect("hidden row");
    assert_eq!(row.reason_label, "Waiting for vendor update");
}

#[test]
fn unhide_restores_finding_kpis_and_gate() {
    let (cve, perf, drivers) = templar_scans();
    let baseline = build_snapshot(cve.clone(), perf.clone(), drivers.clone(), &empty_hidden(), "pt");
    let hidden = hide_ids(&[("security", "runtime-systemd")]);
    let hidden_snap = build_snapshot(cve.clone(), perf.clone(), drivers.clone(), &hidden, "pt");
    assert_eq!(hidden_snap.kpis.fail, baseline.kpis.fail - 1);
    assert!(hidden_snap
        .findings
        .iter()
        .all(|row| row.id != "runtime-systemd"));

    let restored = build_snapshot(cve, perf, drivers, &empty_hidden(), "pt");
    assert_eq!(restored.kpis.fail, baseline.kpis.fail);
    assert_eq!(restored.gate, baseline.gate);
    assert!(restored.findings.iter().any(|row| row.id == "runtime-systemd"));
    assert!(restored.hidden.is_empty());
}
