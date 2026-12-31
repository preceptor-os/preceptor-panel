use std::fs;
use std::os::unix::fs::PermissionsExt;
use std::sync::Mutex;

use preceptor_panel_core::persist::{hide_finding, load_hidden, unhide_finding};
use tempfile::TempDir;

static ENV_LOCK: Mutex<()> = Mutex::new(());

fn with_temp_xdg<F: FnOnce(&TempDir)>(f: F) {
    let _guard = ENV_LOCK.lock().expect("env lock");
    let tmp = TempDir::new().expect("temp dir");
    std::env::set_var("XDG_CONFIG_HOME", tmp.path());
    f(&tmp);
}

#[test]
fn hidden_json_persists_under_xdg_config_home_mode_0600() {
    with_temp_xdg(|tmp| {
        hide_finding("security", "ARCH-AVG-1420", "accepted").expect("hide");
        let path = tmp.path().join("preceptor-panel").join("hidden.json");
        assert!(path.is_file(), "hidden.json missing at {}", path.display());
        let mode = fs::metadata(&path).expect("meta").permissions().mode() & 0o777;
        assert_eq!(mode, 0o600);
        let loaded = load_hidden().expect("load");
        assert_eq!(loaded.hidden.len(), 1);
        assert_eq!(loaded.hidden[0].id, "ARCH-AVG-1420");
        assert_eq!(loaded.hidden[0].reason, "accepted");

        unhide_finding("security", "ARCH-AVG-1420").expect("unhide");
        let loaded = load_hidden().expect("reload");
        assert!(loaded.hidden.is_empty());
        let mode = fs::metadata(&path).expect("meta").permissions().mode() & 0o777;
        assert_eq!(mode, 0o600);
    });
}

#[test]
fn hide_default_reason_is_vendor_wait() {
    with_temp_xdg(|_| {
        hide_finding("drivers", "pam_fingerprint_unwired", "vendor_wait").expect("hide");
        let loaded = load_hidden().expect("load");
        assert_eq!(loaded.hidden[0].reason, "vendor_wait");
    });
}
