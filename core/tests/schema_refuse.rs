mod common;

use preceptor_panel_core::adapt_cve;
use preceptor_panel_core::adapt_drivers;
use preceptor_panel_core::adapt_perf;
use preceptor_panel_core::resolve::{contains_rfc1918, looks_like_url, validate_env_engine};
use serde_json::{json, Value};

use common::load_fixture;

#[test]
fn cve_accepts_string_schema() {
    let snap = adapt_cve(&load_fixture("cve-scan-templar.json")).expect("cve");
    assert!(snap.ok);
    assert_eq!(snap.engine_gate, "BLOQUEADO");
}

#[test]
fn cve_refuses_wrong_string() {
    let mut data = load_fixture("cve-scan-templar.json");
    data["schema_version"] = json!("2.0.0");
    assert!(adapt_cve(&data).is_err());
}

#[test]
fn cve_refuses_numeric_schema() {
    let mut data = load_fixture("cve-scan-templar.json");
    data["schema_version"] = json!(1);
    assert!(adapt_cve(&data).is_err());
}

#[test]
fn perf_accepts_string_schema() {
    let snap = adapt_perf(&load_fixture("perf-scan-templar.json"), true).expect("perf");
    assert!(snap.ok);
    assert_eq!(snap.engine_gate, "ATENCAO");
}

#[test]
fn perf_refuses_wrong_string() {
    let mut data = load_fixture("perf-scan-templar.json");
    data["schema_version"] = json!("1.0.1");
    assert!(adapt_perf(&data, true).is_err());
}

#[test]
fn perf_refuses_read_only_false() {
    let mut data = load_fixture("perf-scan-templar.json");
    data["read_only"] = json!(false);
    assert!(adapt_perf(&data, true).is_err());
}

#[test]
fn drivers_accepts_integer_schema() {
    let snap = adapt_drivers(&load_fixture("drivers-scan-templar.json")).expect("drivers");
    assert!(snap.ok);
}

#[test]
fn drivers_refuses_string_one() {
    let mut data = load_fixture("drivers-scan-templar.json");
    data["schema_version"] = json!("1");
    assert!(adapt_drivers(&data).is_err());
}

#[test]
fn drivers_refuses_string_semver() {
    let mut data = load_fixture("drivers-scan-templar.json");
    data["schema_version"] = json!("1.0.0");
    assert!(adapt_drivers(&data).is_err());
}

#[test]
fn drivers_refuses_bool() {
    let mut data = load_fixture("drivers-scan-templar.json");
    data["schema_version"] = json!(true);
    assert!(adapt_drivers(&data).is_err());
}

#[test]
fn cve_refuses_non_object_finding() {
    let mut data = load_fixture("cve-scan-templar.json");
    data["findings"]
        .as_array_mut()
        .expect("findings")
        .push(Value::String("not-an-object".into()));
    assert!(adapt_cve(&data).is_err());
}

#[test]
fn perf_refuses_non_object_finding() {
    let mut data = load_fixture("perf-scan-templar.json");
    data["findings"]
        .as_array_mut()
        .expect("findings")
        .push(Value::Null);
    assert!(adapt_perf(&data, true).is_err());
}

#[test]
fn drivers_refuses_non_object_finding() {
    let mut data = load_fixture("drivers-scan-templar.json");
    data["findings"]
        .as_array_mut()
        .expect("findings")
        .push(Value::String("bad".into()));
    assert!(adapt_drivers(&data).is_err());
}

#[test]
fn resolver_rejects_url_and_rfc1918() {
    assert!(looks_like_url("https://example.invalid/engine"));
    let rfc1918_sample = ["10", "1", "2", "3"].join(".");
    assert!(contains_rfc1918(&format!("engine-at-{rfc1918_sample}")));
    assert!(validate_env_engine("https://example.invalid/bin").is_none());
    assert!(validate_env_engine("relative/bin").is_none());
}
