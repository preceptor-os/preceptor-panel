use std::fs;
use std::path::PathBuf;

use preceptor_panel_core::adapters::{adapt_cve, adapt_drivers, adapt_perf};
use preceptor_panel_core::model::{HiddenFile, ModuleScan};
use serde_json::Value;

pub fn fixtures_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../tests/fixtures")
}

pub fn load_fixture(name: &str) -> Value {
    let path = fixtures_dir().join(name);
    let text = fs::read_to_string(&path).unwrap_or_else(|e| panic!("read {}: {e}", path.display()));
    serde_json::from_str(&text).unwrap_or_else(|e| panic!("parse {}: {e}", path.display()))
}

#[allow(dead_code)]
pub fn templar_scans() -> (ModuleScan, ModuleScan, ModuleScan) {
    let cve = adapt_cve(&load_fixture("cve-scan-templar.json")).expect("cve fixture");
    let perf = adapt_perf(&load_fixture("perf-scan-templar.json"), true).expect("perf fixture");
    let drivers = adapt_drivers(&load_fixture("drivers-scan-templar.json")).expect("drivers fixture");
    (cve, perf, drivers)
}

#[allow(dead_code)]
pub fn empty_hidden() -> HiddenFile {
    HiddenFile::default()
}
