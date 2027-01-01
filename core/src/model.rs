use serde::{Deserialize, Serialize};
use serde_json::Value;

pub const GATE_BLOQUEADO: &str = "BLOQUEADO";
pub const GATE_ATENCAO: &str = "ATENCAO";
pub const GATE_PARCIAL: &str = "PARCIAL";
pub const GATE_LIMPO: &str = "LIMPO";

pub fn gate_rank(gate: &str) -> u8 {
    match gate {
        GATE_BLOQUEADO => 3,
        GATE_ATENCAO => 2,
        GATE_PARCIAL => 1,
        _ => 0,
    }
}

pub fn status_rank(status: &str) -> u8 {
    match status {
        "FAIL" => 0,
        "WARN" => 1,
        "PASS" => 2,
        _ => 9,
    }
}

pub fn severity_rank(severity: &str) -> u8 {
    match severity {
        "CRITICAL" => 0,
        "HIGH" => 1,
        "MEDIUM" => 2,
        "LOW" => 3,
        "INFO" => 4,
        _ => 9,
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Finding {
    pub module: String,
    pub id: String,
    pub status: String,
    pub severity: String,
    pub title: String,
    pub detail: String,
    pub recommendation: String,
    #[serde(default)]
    pub hidden: bool,
    #[serde(default)]
    pub reason: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub reason_label: String,
    #[serde(default, skip_serializing)]
    pub is_kev: bool,
}

#[derive(Debug, Clone)]
pub struct ModuleScan {
    pub module: String,
    pub ok: bool,
    pub engine_gate: String,
    pub findings: Vec<Finding>,
    pub plan: Value,
    pub raw: Value,
    pub error: Option<String>,
    pub critical_count: u32,
    pub kev_count: u32,
}

impl ModuleScan {
    pub fn failed(module: &str, error: impl Into<String>) -> Self {
        Self {
            module: module.to_string(),
            ok: false,
            engine_gate: GATE_PARCIAL.to_string(),
            findings: Vec::new(),
            plan: Value::Object(Default::default()),
            raw: Value::Null,
            error: Some(error.into()),
            critical_count: 0,
            kev_count: 0,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HiddenEntry {
    pub module: String,
    pub id: String,
    pub reason: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct HiddenFile {
    #[serde(default)]
    pub hidden: Vec<HiddenEntry>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CachedModule {
    pub ok: bool,
    #[serde(default)]
    pub error: Option<String>,
    #[serde(default)]
    pub raw: Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct LastScan {
    pub schema_version: u32,
    #[serde(default)]
    pub scanned_at: String,
    pub security: CachedModule,
    pub performance: CachedModule,
    pub drivers: CachedModule,
}

#[derive(Debug, Clone, Serialize)]
pub struct Kpis {
    pub fail: u32,
    pub warn: u32,
    pub pass: u32,
    pub hidden: u32,
    pub critical: u32,
    pub kev: u32,
}

#[derive(Debug, Clone, Serialize)]
pub struct ModuleKpis {
    pub gate: String,
    pub fail: u32,
    pub warn: u32,
    pub pass: u32,
    pub error: Option<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct ModulesOut {
    pub security: ModuleKpis,
    pub performance: ModuleKpis,
    pub drivers: ModuleKpis,
}

#[derive(Debug, Clone, Serialize)]
pub struct PlansOut {
    pub security: Value,
    pub performance: Value,
    pub drivers: Value,
}

#[derive(Debug, Clone, Serialize)]
pub struct Snapshot {
    pub schema_version: u32,
    pub locale: String,
    pub gate: String,
    pub kpis: Kpis,
    pub modules: ModulesOut,
    pub findings: Vec<Finding>,
    pub hidden: Vec<Finding>,
    pub plans: PlansOut,
    pub updates: crate::updates::UpdatesOut,
}
