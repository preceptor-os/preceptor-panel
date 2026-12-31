use serde_json::Value;

use crate::error::{CoreError, Result};
use crate::jsonutil::{require_object, require_object_items, str_field};
use crate::model::{Finding, ModuleScan};

fn require_drivers_schema(data: &Value) -> Result<&serde_json::Map<String, Value>> {
    let report = require_object(data, "Drivers")?;
    match report.get("schema_version") {
        Some(Value::Number(n)) if n.as_i64() == Some(1) && n.as_u64() == Some(1) => {}
        other => {
            return Err(CoreError::schema(format!(
                "Drivers schema_version refused: {other:?}"
            )));
        }
    }
    require_object_items(report.get("findings"), "Drivers findings")?;
    Ok(report)
}

fn drivers_severity(status: &str) -> &'static str {
    match status.to_ascii_uppercase().as_str() {
        "PASS" => "INFO",
        "WARN" => "MEDIUM",
        "FAIL" => "HIGH",
        _ => "INFO",
    }
}

fn drivers_gate(status: &str) -> &'static str {
    match status {
        "FAIL" => "BLOQUEADO",
        "WARN" => "ATENCAO",
        "PASS" => "LIMPO",
        _ => "ATENCAO",
    }
}

pub fn adapt_drivers(data: &Value) -> Result<ModuleScan> {
    let report = require_drivers_schema(data)?;
    let mut findings = Vec::new();
    for item in require_object_items(report.get("findings"), "Drivers findings")? {
        let status_raw = str_field(item, "severity");
        let status_up = if status_raw.is_empty() {
            "WARN".to_string()
        } else {
            status_raw.to_ascii_uppercase()
        };
        let status = if matches!(status_up.as_str(), "PASS" | "WARN" | "FAIL") {
            status_up.clone()
        } else {
            "WARN".to_string()
        };
        let recipe = item.get("recipe_id");
        let recommendation = match recipe {
            Some(Value::String(s)) if !s.is_empty() => s.clone(),
            Some(Value::Null) | None => str_field(item, "state"),
            Some(other) if !other.is_null() => other.to_string().trim_matches('"').to_string(),
            _ => str_field(item, "state"),
        };
        let id = str_field(item, "id");
        findings.push(Finding {
            module: "drivers".to_string(),
            id: id.clone(),
            status,
            severity: drivers_severity(&status_up).to_string(),
            title: id,
            detail: str_field(item, "detail"),
            recommendation,
            hidden: false,
            reason: String::new(),
            reason_label: String::new(),
            is_kev: false,
        });
    }
    let raw_status = {
        let s = str_field(report, "status");
        if s.is_empty() {
            "WARN".to_string()
        } else {
            s.to_ascii_uppercase()
        }
    };
    let plan = report
        .get("plan")
        .cloned()
        .filter(Value::is_object)
        .unwrap_or(Value::Object(Default::default()));
    Ok(ModuleScan {
        module: "drivers".to_string(),
        ok: true,
        engine_gate: drivers_gate(&raw_status).to_string(),
        findings,
        plan,
        raw: data.clone(),
        error: None,
        critical_count: 0,
        kev_count: 0,
    })
}
