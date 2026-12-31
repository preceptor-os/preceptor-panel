use serde_json::Value;

use crate::error::{CoreError, Result};
use crate::jsonutil::{bool_field, require_object, require_object_items, str_field, u32_field};
use crate::model::{Finding, ModuleScan};

const CVE_SCHEMA: &str = "1.0.0";

fn require_cve_schema(data: &Value) -> Result<&serde_json::Map<String, Value>> {
    let report = require_object(data, "CVE")?;
    match report.get("schema_version") {
        Some(Value::String(version)) if version == CVE_SCHEMA => {}
        other => {
            return Err(CoreError::schema(format!(
                "CVE schema_version refused: {other:?}"
            )));
        }
    }
    require_object_items(report.get("findings"), "CVE findings")?;
    if report.contains_key("health_checks") {
        require_object_items(report.get("health_checks"), "CVE health_checks")?;
    }
    if !report.get("summary").map(Value::is_object).unwrap_or(false) {
        return Err(CoreError::schema("CVE summary is missing or not an object"));
    }
    Ok(report)
}

fn finding_status(severity: &str, is_kev: bool) -> &'static str {
    let sev = severity.to_ascii_uppercase();
    if sev == "CRITICAL" || sev == "HIGH" || is_kev {
        "FAIL"
    } else if sev == "MEDIUM" || sev == "LOW" {
        "WARN"
    } else {
        "PASS"
    }
}

fn health_severity(status: &str) -> &'static str {
    match status.to_ascii_uppercase().as_str() {
        "PASS" => "INFO",
        "WARN" => "MEDIUM",
        "FAIL" => "HIGH",
        _ => "INFO",
    }
}

pub fn adapt_cve(data: &Value) -> Result<ModuleScan> {
    let report = require_cve_schema(data)?;
    let mut findings = Vec::new();
    for item in require_object_items(report.get("findings"), "CVE findings")? {
        let severity = {
            let raw = str_field(item, "severity");
            if raw.is_empty() {
                "INFO".to_string()
            } else {
                raw
            }
        };
        let is_kev = bool_field(item, "is_kev");
        let id = str_field(item, "id");
        let title = {
            let t = str_field(item, "title");
            if t.is_empty() {
                id.clone()
            } else {
                t
            }
        };
        findings.push(Finding {
            module: "security".to_string(),
            id,
            status: finding_status(&severity, is_kev).to_string(),
            severity,
            title,
            detail: str_field(item, "evidence"),
            recommendation: str_field(item, "remediation"),
            hidden: false,
            reason: String::new(),
            reason_label: String::new(),
            is_kev,
        });
    }
    let health = report
        .get("health_checks")
        .cloned()
        .unwrap_or(Value::Array(Vec::new()));
    for item in require_object_items(Some(&health), "CVE health_checks")? {
        let status_raw = str_field(item, "status");
        let status_up = if status_raw.is_empty() {
            "PASS".to_string()
        } else {
            status_raw.to_ascii_uppercase()
        };
        let status = if matches!(status_up.as_str(), "PASS" | "WARN" | "FAIL") {
            status_up.clone()
        } else {
            "WARN".to_string()
        };
        let id = str_field(item, "id");
        let title = {
            let name = str_field(item, "name");
            if name.is_empty() {
                id.clone()
            } else {
                name
            }
        };
        findings.push(Finding {
            module: "security".to_string(),
            id,
            status,
            severity: health_severity(&status_up).to_string(),
            title,
            detail: str_field(item, "detail"),
            recommendation: str_field(item, "remediation"),
            hidden: false,
            reason: String::new(),
            reason_label: String::new(),
            is_kev: false,
        });
    }
    let summary = report
        .get("summary")
        .and_then(Value::as_object)
        .ok_or_else(|| CoreError::schema("CVE summary is missing or not an object"))?;
    let gate = {
        let g = str_field(summary, "gate_status");
        if g.is_empty() {
            "PARCIAL".to_string()
        } else {
            g
        }
    };
    let plan = report
        .get("update_plan")
        .cloned()
        .unwrap_or(Value::Object(Default::default()));
    Ok(ModuleScan {
        module: "security".to_string(),
        ok: true,
        engine_gate: gate,
        findings,
        plan,
        raw: data.clone(),
        error: None,
        critical_count: u32_field(summary, "critical_count"),
        kev_count: u32_field(summary, "kev_count"),
    })
}
