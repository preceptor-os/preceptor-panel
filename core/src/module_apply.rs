use serde::Serialize;
use serde_json::Value;

use crate::apply::ApplyResult;
use crate::error::{CoreError, Result};
use crate::jsonutil::{parse_json_object, parse_json_stream, str_field};
use crate::prefs::{canon_perf_mode, load_prefs};
use crate::resolve::{
    drivers_apply_argv, drivers_plan_argv, perf_apply_argv, perf_plan_argv, perf_revert_argv,
    resolve_engine,
};
use crate::runner::run_argv;

const PERF_TIMEOUT: u64 = 180;
const DRIVERS_TIMEOUT: u64 = 180;

#[derive(Debug, Clone, Serialize)]
pub struct ModulePreview {
    pub module: String,
    pub action: String,
    pub count: u32,
    pub action_available: bool,
    pub helper_installed: bool,
    pub steps: Vec<String>,
    pub items: Vec<String>,
    pub warning_note: String,
    #[serde(default)]
    pub mode: String,
    #[serde(default)]
    pub power_profile: String,
    #[serde(default)]
    pub actions: Vec<PerfAction>,
}

#[derive(Debug, Clone, Serialize)]
pub struct PerfAction {
    pub id: String,
    pub title: String,
    pub effect: String,
    pub kind: String,
}

fn engine_or_missing(module: &str) -> Result<std::path::PathBuf> {
    resolve_engine(module).ok_or_else(|| CoreError::msg(format!("{module} engine not found")))
}

fn helper_present(path: &str) -> bool {
    std::path::Path::new(path).is_file()
}

fn current_power_profile() -> String {
    let bin = std::path::Path::new("/usr/bin/powerprofilesctl");
    if !bin.is_file() {
        return String::new();
    }
    let result = run_argv(
        &[bin.to_string_lossy().into_owned(), "get".to_string()],
        5,
    );
    if result.returncode == 0 {
        result.stdout.trim().to_string()
    } else {
        String::new()
    }
}

fn mode_power_target(mode: &str) -> &'static str {
    match mode {
        "game" => "performance",
        "battery" => "power-saver",
        _ => "balanced",
    }
}

fn action(id: &str, title: &str, effect: &str, kind: &str) -> PerfAction {
    PerfAction {
        id: id.to_string(),
        title: title.to_string(),
        effect: effect.to_string(),
        kind: kind.to_string(),
    }
}

fn mode_actions(mode: &str, lang: &str, chassis: &str) -> Vec<PerfAction> {
    let pt = lang != "en";
    let swappiness = if chassis == "workstation" { 10 } else { 60 };
    let mut actions = Vec::new();
    match mode {
        "game" => {
            actions.push(action(
                "power",
                if pt { "Perfil de energia" } else { "Power profile" },
                if pt {
                    "Define performance agora. Em AC, o helper mantém esse perfil depois do boot."
                } else {
                    "Sets performance now. On AC, the helper keeps that profile after boot."
                },
                "apply",
            ));
            actions.push(action(
                "swappiness",
                if pt { "Uso de swap" } else { "Swap usage" },
                &if pt {
                    format!("Grava vm.swappiness={swappiness} para o chassis {chassis}.")
                } else {
                    format!("Writes vm.swappiness={swappiness} for the {chassis} chassis.")
                },
                "apply",
            ));
            actions.push(action(
                "thp",
                "Transparent hugepages",
                if pt {
                    "Define THP como madvise, sem forçar always."
                } else {
                    "Sets THP to madvise, never always."
                },
                "apply",
            ));
            actions.push(action(
                "tmp",
                "/tmp",
                if pt {
                    "Remonta /tmp com nosuid,nodev quando a linha tmpfs já existe."
                } else {
                    "Remounts /tmp with nosuid,nodev when a tmpfs line already exists."
                },
                "apply",
            ));
            actions.push(action(
                "caches",
                if pt { "Caches de build" } else { "Build caches" },
                if pt {
                    "Tira caches do usuário de /tmp para não perder trabalho em tmpfs."
                } else {
                    "Moves user caches off /tmp so tmpfs does not drop build work."
                },
                "apply",
            ));
        }
        "battery" => {
            actions.push(action(
                "power",
                if pt { "Perfil de energia" } else { "Power profile" },
                if pt {
                    "Define power-saver agora para reduzir clock e consumo."
                } else {
                    "Sets power-saver now to reduce clocks and drain."
                },
                "session",
            ));
            actions.push(action(
                "helper",
                if pt { "Memória e caches" } else { "Memory and caches" },
                if pt {
                    "Não altera swappiness, THP nem caches. O apply privilegiado forçaria performance em AC."
                } else {
                    "Does not change swappiness, THP or caches. Privileged apply would force performance on AC."
                },
                "session",
            ));
            actions.push(action(
                "kept",
                if pt { "Ajustes já aplicados" } else { "Already applied tunables" },
                if pt {
                    "Swappiness, THP e caches permanecem como estão. Reverter tuning desfaz o helper."
                } else {
                    "Swappiness, THP and caches stay as they are. Revert tuning undoes the helper."
                },
                "session",
            ));
        }
        _ => {
            actions.push(action(
                "power",
                if pt { "Perfil de energia" } else { "Power profile" },
                if pt {
                    "Define balanced para trabalho contínuo, compilação e escritório, sem clock máximo o tempo todo."
                } else {
                    "Sets balanced for sustained work, builds and office use, without holding max clocks."
                },
                "session",
            ));
            actions.push(action(
                "helper",
                if pt { "Memória e caches" } else { "Memory and caches" },
                if pt {
                    "Não altera swappiness, THP nem caches neste modo. Só o perfil balanced muda agora."
                } else {
                    "Does not change swappiness, THP or caches in this mode. Only the balanced profile changes now."
                },
                "session",
            ));
            actions.push(action(
                "kept",
                if pt { "Ajustes já aplicados" } else { "Already applied tunables" },
                if pt {
                    "Se o modo Jogo já aplicou memória e caches, esses ajustes continuam. Use Reverter tuning para desfazer."
                } else {
                    "If Gaming already applied memory and caches, those tunables remain. Use Revert tuning to undo them."
                },
                "session",
            ));
        }
    }
    actions.push(action(
        "manual",
        if pt { "Fora desta configuração" } else { "Outside this configuration" },
        if pt {
            "BIOS, banda Wi-Fi, governor da CPU, serviços ociosos e ventoinhas continuam manuais."
        } else {
            "BIOS, Wi-Fi band, CPU governor, idle services and fans stay manual."
        },
        "manual",
    ));
    actions
}

fn perf_preview(lang: &str) -> Result<ModulePreview> {
    let engine = engine_or_missing("performance")?;
    let result = run_argv(&perf_plan_argv(&engine), 30);
    if result.transport_failed() {
        return Err(CoreError::msg(
            result
                .os_error
                .unwrap_or_else(|| "performance plan timed out".to_string()),
        ));
    }
    let report = parse_json_object(&result.stdout)?;
    let mut items = Vec::new();
    let mut steps = Vec::new();
    if let Some(findings) = report.get("findings").and_then(Value::as_array) {
        for item in findings {
            let Some(obj) = item.as_object() else {
                continue;
            };
            let status = str_field(obj, "status");
            if status == "PASS" {
                continue;
            }
            let id = str_field(obj, "id");
            let eligible = matches!(obj.get("apply_eligible"), Some(Value::Bool(true)));
            if eligible {
                items.push(id.clone());
            }
            steps.push(format!(
                "{id}: {} ({})",
                str_field(obj, "title"),
                if eligible { "apply" } else { "manual" }
            ));
        }
    }
    let helper_installed = helper_present("/usr/local/libexec/preceptor-perf-apply");
    let mode = load_prefs()
        .ok()
        .and_then(|prefs| canon_perf_mode(&prefs.perf_mode).ok())
        .unwrap_or_else(|| "work".to_string());
    let chassis = report
        .get("host")
        .and_then(Value::as_object)
        .map(|host| str_field(host, "resolved_profile"))
        .filter(|value| !value.is_empty())
        .unwrap_or_else(|| "laptop".to_string());
    let actions = mode_actions(&mode, lang, &chassis);
    let power_ok = std::path::Path::new("/usr/bin/powerprofilesctl").is_file();
    let action_available = match mode.as_str() {
        "game" => helper_installed && power_ok,
        _ => power_ok,
    };
    Ok(ModulePreview {
        module: "performance".to_string(),
        action: "apply".to_string(),
        count: actions.iter().filter(|row| row.kind != "manual").count() as u32,
        action_available,
        helper_installed,
        steps,
        items,
        warning_note: if action_available {
            String::new()
        } else if !power_ok {
            "powerprofilesctl is not installed".to_string()
        } else {
            "preceptor-perf-apply helper is not installed".to_string()
        },
        mode,
        power_profile: current_power_profile(),
        actions,
    })
}

fn drivers_preview(lang: &str) -> Result<ModulePreview> {
    let engine = engine_or_missing("drivers")?;
    let result = run_argv(&drivers_plan_argv(&engine, lang), 30);
    if result.transport_failed() {
        return Err(CoreError::msg(
            result
                .os_error
                .unwrap_or_else(|| "drivers plan timed out".to_string()),
        ));
    }
    let report = parse_json_object(&result.stdout)?;
    let plan = report.get("plan").and_then(Value::as_object);
    let mut items = Vec::new();
    if let Some(recipes) = plan.and_then(|row| row.get("recipes")).and_then(Value::as_array) {
        for recipe in recipes {
            if let Some(obj) = recipe.as_object() {
                let id = str_field(obj, "recipe_id");
                if !id.is_empty() && id != "noop-verify-only" {
                    items.push(id);
                }
            }
        }
    }
    let mut steps = plan
        .and_then(|row| row.get("steps"))
        .and_then(Value::as_array)
        .map(|rows| {
            rows.iter()
                .filter_map(Value::as_str)
                .map(ToString::to_string)
                .collect::<Vec<_>>()
        })
        .unwrap_or_default();
    if items.is_empty() {
        steps.push("Nenhuma receita de driver pendente neste host.".to_string());
    }
    let helper_installed = helper_present("/usr/local/libexec/preceptor-drivers-apply");
    Ok(ModulePreview {
        module: "drivers".to_string(),
        action: "apply".to_string(),
        count: items.len() as u32,
        action_available: !items.is_empty() && helper_installed,
        helper_installed,
        steps,
        items,
        warning_note: if helper_installed {
            String::new()
        } else {
            "preceptor-drivers-apply helper is not installed".to_string()
        },
        mode: String::new(),
        power_profile: String::new(),
        actions: Vec::new(),
    })
}

pub fn preview_module(module: &str, lang: &str) -> Result<ModulePreview> {
    match module {
        "performance" => perf_preview(lang),
        "drivers" => drivers_preview(lang),
        other => Err(CoreError::msg(format!(
            "module refused: {other} (expected performance|drivers)"
        ))),
    }
}

fn result_from_run(module: &str, action: &str, result: crate::runner::RunResult) -> ApplyResult {
    if result.transport_failed() {
        return ApplyResult {
            ok: false,
            status: "failed".to_string(),
            provider: module.to_string(),
            plan_id: action.to_string(),
            log: result
                .os_error
                .unwrap_or_else(|| format!("{module} {action} timed out")),
        };
    }
    let parsed = if module == "drivers" {
        parse_json_stream(&result.stdout)
            .ok()
            .and_then(|rows| rows.last().cloned())
    } else {
        parse_json_object(&result.stdout).ok()
    };
    let log = if let Some(value) = parsed {
        value
            .get("summary")
            .and_then(|row| row.get("message"))
            .and_then(Value::as_str)
            .map(ToString::to_string)
            .or_else(|| {
                value
                    .get("apply")
                    .and_then(|row| row.get("skipped_reason"))
                    .and_then(Value::as_str)
                    .map(ToString::to_string)
            })
            .unwrap_or_else(|| result.stdout.trim().to_string())
    } else if result.stderr.trim().is_empty() {
        result.stdout
    } else {
        result.stderr
    };
    let denied = result.returncode == 126 || result.returncode == 127;
    ApplyResult {
        ok: result.returncode == 0,
        status: if result.returncode == 0 {
            "ok".to_string()
        } else if denied {
            "denied".to_string()
        } else {
            "failed".to_string()
        },
        provider: module.to_string(),
        plan_id: action.to_string(),
        log,
    }
}

pub fn apply_module(module: &str, confirm: bool, lang: &str) -> Result<ApplyResult> {
    if !confirm {
        return Ok(ApplyResult {
            ok: false,
            status: "cancelled".to_string(),
            provider: module.to_string(),
            plan_id: String::new(),
            log: "confirmation required".to_string(),
        });
    }
    let preview = preview_module(module, lang)?;
    if !preview.action_available {
        return Ok(ApplyResult {
            ok: false,
            status: if preview.count == 0 {
                "current".to_string()
            } else {
                "missing".to_string()
            },
            provider: module.to_string(),
            plan_id: preview.action,
            log: if preview.warning_note.is_empty() {
                "nothing to apply".to_string()
            } else {
                preview.warning_note
            },
        });
    }
    if module == "performance" {
        return apply_performance_mode(&preview.mode);
    }
    let engine = engine_or_missing(module)?;
    let argv = drivers_apply_argv(&engine, lang);
    Ok(result_from_run(module, "apply", run_argv(&argv, DRIVERS_TIMEOUT)))
}

fn set_power_profile(target: &str) -> Result<String> {
    let bin = std::path::Path::new("/usr/bin/powerprofilesctl");
    if !bin.is_file() {
        return Err(CoreError::msg("powerprofilesctl is not installed"));
    }
    let result = run_argv(
        &[
            bin.to_string_lossy().into_owned(),
            "set".to_string(),
            target.to_string(),
        ],
        10,
    );
    if result.returncode == 0 {
        Ok(format!("power profile set to {target}"))
    } else {
        Err(CoreError::msg(if result.stderr.trim().is_empty() {
            format!("powerprofilesctl set {target} failed")
        } else {
            result.stderr
        }))
    }
}

fn apply_performance_mode(mode: &str) -> Result<ApplyResult> {
    let mode = canon_perf_mode(mode)?;
    let mut logs = Vec::new();
    if mode == "game" {
        let engine = engine_or_missing("performance")?;
        let helper = result_from_run(
            "performance",
            "apply",
            run_argv(&perf_apply_argv(&engine), PERF_TIMEOUT),
        );
        logs.push(helper.log.clone());
        if !helper.ok {
            return Ok(helper);
        }
    }
    match set_power_profile(mode_power_target(&mode)) {
        Ok(msg) => logs.push(msg),
        Err(err) => {
            return Ok(ApplyResult {
                ok: false,
                status: "failed".to_string(),
                provider: "performance".to_string(),
                plan_id: mode,
                log: err.to_string(),
            });
        }
    }
    Ok(ApplyResult {
        ok: true,
        status: "ok".to_string(),
        provider: "performance".to_string(),
        plan_id: mode,
        log: logs.join("\n"),
    })
}

pub fn revert_performance(confirm: bool) -> Result<ApplyResult> {
    if !confirm {
        return Ok(ApplyResult {
            ok: false,
            status: "cancelled".to_string(),
            provider: "performance".to_string(),
            plan_id: String::new(),
            log: "confirmation required".to_string(),
        });
    }
    let engine = engine_or_missing("performance")?;
    Ok(result_from_run(
        "performance",
        "revert",
        run_argv(&perf_revert_argv(&engine), PERF_TIMEOUT),
    ))
}
