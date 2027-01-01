use serde_json::Value;

use crate::adapters::{adapt_cve, adapt_drivers, adapt_perf};
use crate::error::Result;
use crate::i18n::{localize_finding, localize_plan, reason_label};
use crate::model::{
    CachedModule, Finding, HiddenFile, Kpis, LastScan, ModuleKpis, ModuleScan, ModulesOut, PlansOut,
    Snapshot,
};
use crate::normalize::{count_status, gate_from_visible, module_gate, sort_findings};
use crate::persist::{hidden_reason, load_hidden, load_last_scan};

fn module_from_cache(module: &str, cached: &CachedModule) -> ModuleScan {
    if !cached.ok {
        return ModuleScan::failed(
            module,
            cached
                .error
                .clone()
                .unwrap_or_else(|| "module scan failed".to_string()),
        );
    }
    let adapted = match module {
        "security" => adapt_cve(&cached.raw),
        "performance" => adapt_perf(&cached.raw, true),
        "drivers" => adapt_drivers(&cached.raw),
        _ => Err(crate::error::CoreError::msg("unknown module")),
    };
    match adapted {
        Ok(scan) => scan,
        Err(err) => ModuleScan::failed(module, err.to_string()),
    }
}

pub fn scans_from_cache(cache: &LastScan) -> (ModuleScan, ModuleScan, ModuleScan) {
    (
        module_from_cache("security", &cache.security),
        module_from_cache("performance", &cache.performance),
        module_from_cache("drivers", &cache.drivers),
    )
}

fn apply_hide(findings: Vec<Finding>, hidden: &HiddenFile, locale: &str) -> (Vec<Finding>, Vec<Finding>) {
    let mut visible = Vec::new();
    let mut hidden_rows = Vec::new();
    for mut row in findings {
        if let Some(reason) = hidden_reason(hidden, &row.module, &row.id) {
            row.hidden = true;
            row.reason = reason.to_string();
            row.reason_label = reason_label(reason, locale);
            hidden_rows.push(localize_finding(&row, locale));
        } else {
            row.hidden = false;
            row.reason.clear();
            row.reason_label.clear();
            visible.push(localize_finding(&row, locale));
        }
    }
    (visible, hidden_rows)
}

fn module_kpis(scan: &ModuleScan, visible: &[Finding]) -> ModuleKpis {
    let rows: Vec<Finding> = visible
        .iter()
        .filter(|row| row.module == scan.module)
        .cloned()
        .collect();
    ModuleKpis {
        gate: module_gate(scan, &rows),
        fail: count_status(&rows, "FAIL"),
        warn: count_status(&rows, "WARN"),
        pass: count_status(&rows, "PASS"),
        error: scan.error.clone(),
    }
}

fn count_critical(rows: &[Finding]) -> u32 {
    rows.iter()
        .filter(|row| row.module == "security" && row.severity.eq_ignore_ascii_case("CRITICAL"))
        .count() as u32
}

fn count_kev(rows: &[Finding]) -> u32 {
    rows.iter()
        .filter(|row| row.module == "security" && row.is_kev)
        .count() as u32
}

pub fn build_snapshot(
    security: ModuleScan,
    performance: ModuleScan,
    drivers: ModuleScan,
    hidden: &HiddenFile,
    locale: &str,
) -> Snapshot {
    let incomplete = !security.ok || !performance.ok || !drivers.ok;
    let mut all = Vec::new();
    if security.ok {
        all.extend(security.findings.clone());
    }
    if performance.ok {
        all.extend(performance.findings.clone());
    }
    if drivers.ok {
        all.extend(drivers.findings.clone());
    }
    let (mut visible, mut hidden_rows) = apply_hide(all, hidden, locale);
    sort_findings(&mut visible);
    sort_findings(&mut hidden_rows);

    let kpis = Kpis {
        fail: count_status(&visible, "FAIL"),
        warn: count_status(&visible, "WARN"),
        pass: count_status(&visible, "PASS"),
        hidden: hidden_rows.len() as u32,
        critical: count_critical(&visible),
        kev: count_kev(&visible),
    };

    Snapshot {
        schema_version: 1,
        locale: locale.to_string(),
        gate: gate_from_visible(&visible, incomplete),
        kpis,
        modules: ModulesOut {
            security: module_kpis(&security, &visible),
            performance: module_kpis(&performance, &visible),
            drivers: module_kpis(&drivers, &visible),
        },
        findings: visible,
        hidden: hidden_rows,
        plans: PlansOut {
            security: localize_plan(&security.plan, locale),
            performance: localize_plan(&performance.plan, locale),
            drivers: localize_plan(&drivers.plan, locale),
        },
        updates: crate::updates::updates_from_scan(&security),
    }
}

pub fn snapshot_from_disk(locale: &str) -> Result<Snapshot> {
    let cache = load_last_scan()?;
    let hidden = load_hidden()?;
    let (security, performance, drivers) = scans_from_cache(&cache);
    Ok(build_snapshot(
        security,
        performance,
        drivers,
        &hidden,
        locale,
    ))
}

pub fn cache_from_scans(
    security: &ModuleScan,
    performance: &ModuleScan,
    drivers: &ModuleScan,
) -> LastScan {
    LastScan {
        schema_version: 1,
        scanned_at: security
            .raw
            .get("generated_at")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string(),
        security: CachedModule {
            ok: security.ok,
            error: security.error.clone(),
            raw: if security.ok {
                security.raw.clone()
            } else {
                Value::Null
            },
        },
        performance: CachedModule {
            ok: performance.ok,
            error: performance.error.clone(),
            raw: if performance.ok {
                performance.raw.clone()
            } else {
                Value::Null
            },
        },
        drivers: CachedModule {
            ok: drivers.ok,
            error: drivers.error.clone(),
            raw: if drivers.ok {
                drivers.raw.clone()
            } else {
                Value::Null
            },
        },
    }
}
