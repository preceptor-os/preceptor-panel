use crate::adapters::{adapt_cve, adapt_drivers, adapt_perf};
use crate::error::Result;
use crate::jsonutil::parse_json_object;
use crate::model::{ModuleScan, Snapshot};
use crate::persist::{load_hidden, save_last_scan};
use crate::resolve::{cve_scan_argv_mode, drivers_scan_argv, perf_scan_argv, resolve_engine};
use crate::runner::run_argv;
use crate::snapshot::{build_snapshot, cache_from_scans};

const CVE_TIMEOUT: u64 = 90;
const PERF_TIMEOUT: u64 = 30;
const DRIVERS_TIMEOUT: u64 = 30;

fn scan_module(module: &str, lang: &str, offline: bool) -> ModuleScan {
    let Some(engine) = resolve_engine(module) else {
        return ModuleScan::failed(module, format!("{module} engine not found"));
    };
    let engine_text = engine.to_string_lossy();
    if crate::resolve::looks_like_url(&engine_text) || crate::resolve::contains_rfc1918(&engine_text)
    {
        return ModuleScan::failed(module, format!("{module} engine path refused"));
    }
    let (argv, timeout) = match module {
        "security" => (cve_scan_argv_mode(&engine, offline), CVE_TIMEOUT),
        "performance" => (perf_scan_argv(&engine), PERF_TIMEOUT),
        "drivers" => (drivers_scan_argv(&engine, lang), DRIVERS_TIMEOUT),
        _ => return ModuleScan::failed(module, "unknown module"),
    };
    let result = run_argv(&argv, timeout);
    if result.transport_failed() {
        let detail = if result.timed_out {
            format!("{module} scan timed out")
        } else {
            result
                .os_error
                .unwrap_or_else(|| format!("{module} scan failed"))
        };
        return ModuleScan::failed(module, detail);
    }
    let parsed = match parse_json_object(&result.stdout) {
        Ok(value) => value,
        Err(err) => {
            return ModuleScan::failed(
                module,
                format!("{module} JSON refused: {err}; exit {}", result.returncode),
            );
        }
    };
    let adapted = match module {
        "security" => adapt_cve(&parsed),
        "performance" => adapt_perf(&parsed, true),
        "drivers" => adapt_drivers(&parsed),
        _ => Err(crate::error::CoreError::msg("unknown module")),
    };
    match adapted {
        Ok(scan) => scan,
        Err(err) => ModuleScan::failed(module, err.to_string()),
    }
}

pub fn run_scan(lang: &str) -> Result<Snapshot> {
    run_scan_mode(lang, false)
}

pub fn run_scan_mode(lang: &str, offline: bool) -> Result<Snapshot> {
    let security = scan_module("security", lang, offline);
    let performance = scan_module("performance", lang, offline);
    let drivers = scan_module("drivers", lang, offline);
    save_last_scan(&cache_from_scans(&security, &performance, &drivers))?;
    let hidden = load_hidden()?;
    Ok(build_snapshot(
        security,
        performance,
        drivers,
        &hidden,
        lang,
    ))
}
