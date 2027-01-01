use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::PathBuf;

use serde::Serialize;

use crate::error::{CoreError, Result};
use crate::persist::{config_dir, load_last_scan};
use crate::resolve::resolve_dispatch;
use crate::runner::run_argv;
use crate::snapshot::scans_from_cache;
use crate::updates::{plan_id, updates_from_scan};

const APPLY_TIMEOUT: u64 = 1800;
const PROVIDERS: [&str; 3] = ["pacman", "flatpak", "antigravity"];

#[derive(Debug, Clone, Serialize)]
pub struct ApplyPreview {
    pub provider: String,
    pub plan_id: String,
    pub count: u32,
    pub state: String,
    pub action_available: bool,
    pub reboot_recommended: bool,
    pub boot_impact_detected: bool,
    pub warning_note: String,
    pub steps: Vec<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct ApplyResult {
    pub ok: bool,
    pub status: String,
    pub provider: String,
    pub plan_id: String,
    pub log: String,
}

fn lock_path() -> Result<PathBuf> {
    Ok(config_dir()?.join("apply.lock"))
}

struct ApplyLock {
    path: PathBuf,
}

impl ApplyLock {
    fn acquire() -> Result<Self> {
        let path = lock_path()?;
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent)?;
        }
        let mut opts = OpenOptions::new();
        opts.write(true).create_new(true);
        match opts.open(&path) {
            Ok(mut file) => {
                let _ = file.write_all(b"busy\n");
                Ok(Self { path })
            }
            Err(_) => Err(CoreError::msg("apply already running")),
        }
    }
}

impl Drop for ApplyLock {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.path);
    }
}

fn provider_ok(provider: &str) -> Result<()> {
    if PROVIDERS.contains(&provider) {
        Ok(())
    } else {
        Err(CoreError::msg(format!(
            "provider refused: {provider} (expected pacman|flatpak|antigravity)"
        )))
    }
}

pub fn preview_apply(provider: &str) -> Result<ApplyPreview> {
    provider_ok(provider)?;
    let cache = load_last_scan()?;
    let (security, _, _) = scans_from_cache(&cache);
    let updates = updates_from_scan(&security);
    let view = match provider {
        "flatpak" => &updates.flatpak,
        "antigravity" => &updates.antigravity,
        _ => &updates.pacman,
    };
    Ok(ApplyPreview {
        provider: provider.to_string(),
        plan_id: plan_id(&updates, provider),
        count: view.count,
        state: view.state.clone(),
        action_available: view.action_available,
        reboot_recommended: updates.reboot_recommended,
        boot_impact_detected: updates.boot_impact_detected,
        warning_note: updates.warning_note,
        steps: updates.steps,
    })
}

pub fn apply_updates(provider: &str, confirm: bool, expected_plan: &str) -> Result<ApplyResult> {
    provider_ok(provider)?;
    if !confirm {
        return Ok(ApplyResult {
            ok: false,
            status: "cancelled".to_string(),
            provider: provider.to_string(),
            plan_id: String::new(),
            log: "confirmation required".to_string(),
        });
    }
    let preview = preview_apply(provider)?;
    if preview.state == "missing" || preview.state == "partial" {
        return Ok(ApplyResult {
            ok: false,
            status: "missing".to_string(),
            provider: provider.to_string(),
            plan_id: preview.plan_id,
            log: "update data is missing or partial".to_string(),
        });
    }
    if expected_plan.is_empty() || expected_plan != preview.plan_id {
        return Ok(ApplyResult {
            ok: false,
            status: "stale".to_string(),
            provider: provider.to_string(),
            plan_id: preview.plan_id,
            log: "plan changed; confirm again".to_string(),
        });
    }
    if preview.count == 0 {
        return Ok(ApplyResult {
            ok: false,
            status: "current".to_string(),
            provider: provider.to_string(),
            plan_id: preview.plan_id,
            log: "no updates pending".to_string(),
        });
    }
    let _lock = match ApplyLock::acquire() {
        Ok(lock) => lock,
        Err(_) => {
            return Ok(ApplyResult {
                ok: false,
                status: "busy".to_string(),
                provider: provider.to_string(),
                plan_id: preview.plan_id,
                log: "another apply is running".to_string(),
            });
        }
    };
    let Some(dispatch) = resolve_dispatch() else {
        return Ok(ApplyResult {
            ok: false,
            status: "missing".to_string(),
            provider: provider.to_string(),
            plan_id: preview.plan_id,
            log: "preceptor-update-dispatch not found".to_string(),
        });
    };
    let argv = vec![
        dispatch.to_string_lossy().into_owned(),
        "--json".to_string(),
        "apply".to_string(),
        "--provider".to_string(),
        provider.to_string(),
        "--confirm".to_string(),
    ];
    let result = run_argv(&argv, APPLY_TIMEOUT);
    if result.transport_failed() {
        return Ok(ApplyResult {
            ok: false,
            status: "failed".to_string(),
            provider: provider.to_string(),
            plan_id: preview.plan_id,
            log: result
                .os_error
                .unwrap_or_else(|| "dispatch timed out".to_string()),
        });
    }
    if let Ok(parsed) = serde_json::from_str::<serde_json::Value>(result.stdout.trim()) {
        let status = parsed
            .get("status")
            .and_then(|v| v.as_str())
            .unwrap_or("failed")
            .to_string();
        let log = parsed
            .get("log")
            .and_then(|v| v.as_str())
            .unwrap_or(result.stderr.trim())
            .to_string();
        let ok = parsed.get("ok").and_then(|v| v.as_bool()).unwrap_or(false);
        return Ok(ApplyResult {
            ok,
            status,
            provider: provider.to_string(),
            plan_id: preview.plan_id,
            log,
        });
    }
    let denied = result.returncode == 126 || result.returncode == 127;
    Ok(ApplyResult {
        ok: result.returncode == 0,
        status: if result.returncode == 0 {
            "ok".to_string()
        } else if denied {
            "denied".to_string()
        } else {
            "failed".to_string()
        },
        provider: provider.to_string(),
        plan_id: preview.plan_id,
        log: if result.stderr.trim().is_empty() {
            result.stdout
        } else {
            result.stderr
        },
    })
}
