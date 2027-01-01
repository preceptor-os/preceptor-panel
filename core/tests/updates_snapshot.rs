mod common;

use preceptor_panel_core::resolve::cve_scan_argv_mode;
use preceptor_panel_core::snapshot::build_snapshot;
use preceptor_panel_core::updates::updates_from_scan;
use serde_json::json;
use std::path::Path;

use common::{empty_hidden, load_fixture, templar_scans};

#[test]
fn updates_from_templar_fixture() {
    let (cve, perf, drivers) = templar_scans();
    let updates = updates_from_scan(&cve);
    assert_eq!(updates.pacman.state, "available");
    assert_eq!(updates.pacman.count, 11);
    assert_eq!(updates.flatpak.state, "current");
    assert_eq!(updates.flatpak.count, 0);
    assert_eq!(updates.antigravity.state, "available");
    assert_eq!(updates.antigravity.count, 1);
    assert!(updates.reboot_recommended);
    assert!(!updates.health_checks.is_empty());
    let snap = build_snapshot(cve, perf, drivers, &empty_hidden(), "pt");
    assert_eq!(snap.schema_version, 1);
    assert_eq!(snap.updates.pacman.count, 11);
}

#[test]
fn missing_lists_are_not_current() {
    let mut raw = load_fixture("cve-scan-templar.json");
    if let Some(obj) = raw.as_object_mut() {
        obj.remove("pacman_updates");
        obj.remove("flatpak_updates");
        obj.remove("antigravity_updates");
    }
    let scan = preceptor_panel_core::adapt_cve(&raw).expect("cve");
    let updates = updates_from_scan(&scan);
    assert_eq!(updates.pacman.state, "missing");
    assert_eq!(updates.flatpak.state, "missing");
    assert_eq!(updates.antigravity.state, "missing");
}

#[test]
fn offline_feed_is_not_current() {
    let mut raw = load_fixture("cve-scan-templar.json");
    raw["feeds"]["offline_mode"] = json!(true);
    raw["pacman_updates"] = json!([]);
    let scan = preceptor_panel_core::adapt_cve(&raw).expect("cve");
    let updates = updates_from_scan(&scan);
    assert_eq!(updates.pacman.state, "offline");
    assert!(updates.offline);
}

#[test]
fn failed_security_is_partial() {
    let scan = preceptor_panel_core::ModuleScan::failed("security", "engine missing");
    let updates = updates_from_scan(&scan);
    assert_eq!(updates.pacman.state, "partial");
}

#[test]
fn offline_scan_argv_adds_flag() {
    assert_eq!(
        cve_scan_argv_mode(Path::new("/usr/bin/preceptor-cve-center"), true),
        vec![
            "/usr/bin/preceptor-cve-center".to_string(),
            "scan".to_string(),
            "--json".to_string(),
            "--offline".to_string()
        ]
    );
}
