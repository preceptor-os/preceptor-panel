use preceptor_panel_core::jsonutil::parse_json_stream;
use preceptor_panel_core::module_apply::{apply_module, revert_performance};
use preceptor_panel_core::prefs::canon_perf_mode;
use preceptor_panel_core::resolve::{drivers_apply_argv, perf_apply_argv, perf_revert_argv};
use std::path::Path;

#[test]
fn module_apply_requires_confirm() {
    let result = apply_module("performance", false, "pt").expect("cancelled");
    assert!(!result.ok);
    assert_eq!(result.status, "cancelled");
}

#[test]
fn revert_requires_confirm() {
    let result = revert_performance(false).expect("cancelled");
    assert!(!result.ok);
    assert_eq!(result.status, "cancelled");
}

#[test]
fn locked_module_apply_argv() {
    assert_eq!(
        perf_apply_argv(Path::new("/usr/bin/preceptor-perf-center")),
        vec![
            "/usr/bin/preceptor-perf-center".to_string(),
            "apply".to_string(),
            "--confirm".to_string(),
            "--json".to_string()
        ]
    );
    assert_eq!(
        perf_revert_argv(Path::new("/usr/bin/preceptor-perf-center")),
        vec![
            "/usr/bin/preceptor-perf-center".to_string(),
            "revert".to_string(),
            "--confirm".to_string(),
            "--json".to_string()
        ]
    );
    assert_eq!(
        drivers_apply_argv(Path::new("/usr/bin/preceptor-drivers"), "pt"),
        vec![
            "/usr/bin/preceptor-drivers".to_string(),
            "--offline".to_string(),
            "--json".to_string(),
            "--lang".to_string(),
            "pt".to_string(),
            "apply".to_string(),
            "--yes".to_string()
        ]
    );
}

#[test]
fn perf_modes_are_canonical() {
    assert_eq!(canon_perf_mode("trabalho").unwrap(), "work");
    assert_eq!(canon_perf_mode("jogo").unwrap(), "game");
    assert_eq!(canon_perf_mode("bateria").unwrap(), "battery");
    assert!(canon_perf_mode("turbo").is_err());
}

#[test]
fn drivers_apply_stream_keeps_last_object() {
    let rows = parse_json_stream("{\"command\":\"drivers-plan\"}\n{\"command\":\"drivers-apply\"}")
        .expect("stream");
    assert_eq!(rows.len(), 2);
    assert_eq!(rows[1]["command"], "drivers-apply");
}
