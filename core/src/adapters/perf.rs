use serde_json::Value;

use crate::error::{CoreError, Result};
use crate::jsonutil::{require_object, require_object_items, str_field};
use crate::model::{Finding, ModuleScan};

const PERF_SCHEMA: &str = "1.0.0";

fn require_perf_schema(data: &Value, scan: bool) -> Result<&serde_json::Map<String, Value>> {
    let report = require_object(data, "Perf")?;
    match report.get("schema_version") {
        Some(Value::String(version)) if version == PERF_SCHEMA => {}
        other => {
            return Err(CoreError::schema(format!(
                "Perf schema_version refused: {other:?}"
            )));
        }
    }
    require_object_items(report.get("findings"), "Perf findings")?;
    if !report.get("summary").map(Value::is_object).unwrap_or(false) {
        return Err(CoreError::schema("Perf summary is missing or not an object"));
    }
    if scan && report.get("read_only") != Some(&Value::Bool(true)) {
        return Err(CoreError::schema("Perf scan refused: read_only is not true"));
    }
    Ok(report)
}

pub fn adapt_perf(data: &Value, scan: bool) -> Result<ModuleScan> {
    let report = require_perf_schema(data, scan)?;
    let mut findings = Vec::new();
    for item in require_object_items(report.get("findings"), "Perf findings")? {
        let id = str_field(item, "id");
        let title = {
            let t = str_field(item, "title");
            if t.is_empty() {
                id.clone()
            } else {
                t
            }
        };
        let status = {
            let s = str_field(item, "status");
            if s.is_empty() {
                "WARN".to_string()
            } else {
                s
            }
        };
        let severity = {
            let s = str_field(item, "severity");
            if s.is_empty() {
                "INFO".to_string()
            } else {
                s
            }
        };
        findings.push(Finding {
            module: "performance".to_string(),
            id,
            status,
            severity,
            title,
            detail: str_field(item, "evidence"),
            recommendation: str_field(item, "recommendation"),
            hidden: false,
            reason: String::new(),
            reason_label: String::new(),
            is_kev: false,
        });
    }
    let summary = report
        .get("summary")
        .and_then(Value::as_object)
        .ok_or_else(|| CoreError::schema("Perf summary is missing or not an object"))?;
    let gate = {
        let g = str_field(summary, "gate_status");
        if g.is_empty() {
            "PARCIAL".to_string()
        } else {
            g
        }
    };
    let plan = report
        .get("plan")
        .cloned()
        .filter(Value::is_object)
        .unwrap_or(Value::Object(Default::default()));
    Ok(ModuleScan {
        module: "performance".to_string(),
        ok: true,
        engine_gate: gate,
        findings,
        plan,
        raw: data.clone(),
        error: None,
        critical_count: 0,
        kev_count: 0,
    })
}
