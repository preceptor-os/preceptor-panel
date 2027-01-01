use serde::Serialize;
use serde_json::{Map, Value};

use crate::jsonutil::{bool_field, str_field};
use crate::model::ModuleScan;

#[derive(Debug, Clone, Serialize)]
pub struct UpdateItem {
    pub provider: String,
    pub id: String,
    pub name: String,
    pub installed_version: String,
    pub available_version: String,
    pub boot_impact: bool,
    pub extra: String,
}

#[derive(Debug, Clone, Serialize)]
pub struct ProviderUpdates {
    pub id: String,
    pub state: String,
    pub count: u32,
    pub items: Vec<UpdateItem>,
    pub action_available: bool,
}

#[derive(Debug, Clone, Serialize)]
pub struct HealthRow {
    pub id: String,
    pub name: String,
    pub status: String,
    pub detail: String,
    pub remediation: String,
}

#[derive(Debug, Clone, Serialize)]
pub struct UpdatesOut {
    pub freshness: String,
    pub offline: bool,
    pub scanned_at: String,
    pub reboot_recommended: bool,
    pub boot_impact_detected: bool,
    pub helper_installed: bool,
    pub antigravity_helper_installed: bool,
    pub allow_partial_upgrade: bool,
    pub full_upgrade_required: bool,
    pub warning_note: String,
    pub steps: Vec<String>,
    pub safe_command: String,
    pub antigravity_command: String,
    pub pacman: ProviderUpdates,
    pub flatpak: ProviderUpdates,
    pub antigravity: ProviderUpdates,
    pub health_checks: Vec<HealthRow>,
    pub host: Value,
}

fn empty_provider(id: &str, state: &str) -> ProviderUpdates {
    ProviderUpdates {
        id: id.to_string(),
        state: state.to_string(),
        count: 0,
        items: Vec::new(),
        action_available: false,
    }
}

fn provider_state(present: bool, count: u32, offline: bool, module_ok: bool) -> String {
    if !module_ok {
        return "partial".to_string();
    }
    if !present {
        return "missing".to_string();
    }
    if offline {
        return "offline".to_string();
    }
    if count == 0 {
        return "current".to_string();
    }
    "available".to_string()
}

fn object_list<'a>(report: &'a Map<String, Value>, key: &str) -> Option<Vec<&'a Map<String, Value>>> {
    let list = report.get(key)?.as_array()?;
    let mut out = Vec::new();
    for item in list {
        if let Some(obj) = item.as_object() {
            out.push(obj);
        }
    }
    Some(out)
}

fn plan_bool(plan: &Map<String, Value>, key: &str) -> bool {
    bool_field(plan, key)
}

fn plan_steps(plan: &Map<String, Value>) -> Vec<String> {
    plan.get("steps")
        .and_then(Value::as_array)
        .map(|rows| {
            rows.iter()
                .filter_map(Value::as_str)
                .map(ToString::to_string)
                .collect()
        })
        .unwrap_or_default()
}

pub fn updates_from_scan(scan: &ModuleScan) -> UpdatesOut {
    if !scan.ok {
        return UpdatesOut {
            freshness: "missing".to_string(),
            offline: false,
            scanned_at: String::new(),
            reboot_recommended: false,
            boot_impact_detected: false,
            helper_installed: false,
            antigravity_helper_installed: false,
            allow_partial_upgrade: false,
            full_upgrade_required: true,
            warning_note: scan.error.clone().unwrap_or_default(),
            steps: Vec::new(),
            safe_command: String::new(),
            antigravity_command: String::new(),
            pacman: empty_provider("pacman", "partial"),
            flatpak: empty_provider("flatpak", "partial"),
            antigravity: empty_provider("antigravity", "partial"),
            health_checks: Vec::new(),
            host: Value::Null,
        };
    }

    let report = scan.raw.as_object();
    let feeds = report
        .and_then(|row| row.get("feeds"))
        .and_then(Value::as_object);
    let offline = feeds.map(|row| bool_field(row, "offline_mode")).unwrap_or(false);
    let scanned_at = report
        .map(|row| str_field(row, "generated_at"))
        .unwrap_or_default();
    let plan = report
        .and_then(|row| row.get("update_plan"))
        .and_then(Value::as_object);
    let helper_installed = plan.map(|row| plan_bool(row, "helper_installed")).unwrap_or(false);
    let antigravity_helper_installed = plan
        .map(|row| plan_bool(row, "antigravity_helper_installed"))
        .unwrap_or(false);

    let pacman_items = report.and_then(|row| object_list(row, "pacman_updates"));
    let mut pacman_rows = Vec::new();
    if let Some(items) = &pacman_items {
        for item in items {
            let name = str_field(item, "package");
            pacman_rows.push(UpdateItem {
                provider: "pacman".to_string(),
                id: name.clone(),
                name,
                installed_version: str_field(item, "installed_version"),
                available_version: str_field(item, "remote_version"),
                boot_impact: bool_field(item, "boot_impact"),
                extra: str_field(item, "repo"),
            });
        }
    }
    let pacman_count = pacman_rows.len() as u32;
    let pacman_state = provider_state(pacman_items.is_some(), pacman_count, offline, true);

    let flatpak_items = report.and_then(|row| object_list(row, "flatpak_updates"));
    let mut flatpak_rows = Vec::new();
    if let Some(items) = &flatpak_items {
        for item in items {
            let app_id = str_field(item, "app_id");
            let name = {
                let label = str_field(item, "name");
                if label.is_empty() {
                    app_id.clone()
                } else {
                    label
                }
            };
            flatpak_rows.push(UpdateItem {
                provider: "flatpak".to_string(),
                id: app_id,
                name,
                installed_version: str_field(item, "version"),
                available_version: str_field(item, "branch"),
                boot_impact: false,
                extra: str_field(item, "branch"),
            });
        }
    }
    let flatpak_count = flatpak_rows.len() as u32;
    let flatpak_state = provider_state(flatpak_items.is_some(), flatpak_count, offline, true);

    let antigravity_items = report.and_then(|row| object_list(row, "antigravity_updates"));
    let mut antigravity_rows = Vec::new();
    if let Some(items) = &antigravity_items {
        for item in items {
            if !bool_field(item, "update_available") {
                continue;
            }
            let component = str_field(item, "component");
            let name = {
                let label = str_field(item, "display_name");
                if label.is_empty() {
                    component.clone()
                } else {
                    label
                }
            };
            antigravity_rows.push(UpdateItem {
                provider: "antigravity".to_string(),
                id: component,
                name,
                installed_version: str_field(item, "installed_version"),
                available_version: str_field(item, "remote_version"),
                boot_impact: false,
                extra: str_field(item, "detail"),
            });
        }
    }
    let antigravity_count = antigravity_rows.len() as u32;
    let antigravity_state = provider_state(
        antigravity_items.is_some(),
        antigravity_count,
        offline,
        true,
    );

    let mut health_checks = Vec::new();
    if let Some(items) = report.and_then(|row| object_list(row, "health_checks")) {
        for item in items {
            health_checks.push(HealthRow {
                id: str_field(item, "id"),
                name: str_field(item, "name"),
                status: str_field(item, "status"),
                detail: str_field(item, "detail"),
                remediation: str_field(item, "remediation"),
            });
        }
    }

    UpdatesOut {
        freshness: if scanned_at.is_empty() {
            "cached".to_string()
        } else {
            "live".to_string()
        },
        offline,
        scanned_at,
        reboot_recommended: plan
            .map(|row| plan_bool(row, "reboot_recommended"))
            .unwrap_or(false),
        boot_impact_detected: plan
            .map(|row| plan_bool(row, "boot_impact_detected"))
            .unwrap_or(false),
        helper_installed,
        antigravity_helper_installed,
        allow_partial_upgrade: plan
            .map(|row| plan_bool(row, "allow_partial_upgrade"))
            .unwrap_or(false),
        full_upgrade_required: plan
            .map(|row| plan_bool(row, "full_upgrade_required"))
            .unwrap_or(true),
        warning_note: plan
            .map(|row| str_field(row, "warning_note"))
            .unwrap_or_default(),
        steps: plan.map(plan_steps).unwrap_or_default(),
        safe_command: plan
            .map(|row| str_field(row, "safe_command"))
            .unwrap_or_default(),
        antigravity_command: plan
            .map(|row| str_field(row, "antigravity_command"))
            .unwrap_or_default(),
        pacman: ProviderUpdates {
            id: "pacman".to_string(),
            state: pacman_state,
            count: pacman_count,
            action_available: pacman_count > 0 && helper_installed,
            items: pacman_rows,
        },
        flatpak: ProviderUpdates {
            id: "flatpak".to_string(),
            state: flatpak_state,
            count: flatpak_count,
            action_available: flatpak_count > 0,
            items: flatpak_rows,
        },
        antigravity: ProviderUpdates {
            id: "antigravity".to_string(),
            state: antigravity_state,
            count: antigravity_count,
            action_available: antigravity_count > 0 && antigravity_helper_installed,
            items: antigravity_rows,
        },
        health_checks,
        host: report
            .and_then(|row| row.get("host"))
            .cloned()
            .unwrap_or(Value::Null),
    }
}

pub fn plan_id(updates: &UpdatesOut, provider: &str) -> String {
    let provider_view = match provider {
        "flatpak" => &updates.flatpak,
        "antigravity" => &updates.antigravity,
        _ => &updates.pacman,
    };
    let mut parts = vec![
        provider.to_string(),
        updates.scanned_at.clone(),
        provider_view.count.to_string(),
    ];
    for item in &provider_view.items {
        parts.push(format!(
            "{}:{}:{}",
            item.id, item.installed_version, item.available_version
        ));
    }
    parts.join("|")
}
