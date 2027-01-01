use preceptor_panel_core::apply::apply_updates;

#[test]
fn apply_requires_confirm() {
    let result = apply_updates("pacman", false, "").expect("cancelled apply");
    assert!(!result.ok);
    assert_eq!(result.status, "cancelled");
}

#[test]
fn apply_refuses_unknown_provider() {
    let err = apply_updates("aur", true, "").expect_err("unknown provider");
    assert!(err.to_string().contains("provider refused"));
}
