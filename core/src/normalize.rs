use crate::model::{
    gate_rank, severity_rank, status_rank, Finding, ModuleScan, GATE_ATENCAO, GATE_BLOQUEADO,
    GATE_LIMPO, GATE_PARCIAL,
};

pub fn sort_findings(rows: &mut [Finding]) {
    rows.sort_by(|a, b| {
        status_rank(&a.status)
            .cmp(&status_rank(&b.status))
            .then(severity_rank(&a.severity).cmp(&severity_rank(&b.severity)))
            .then(a.module.cmp(&b.module))
            .then(a.id.cmp(&b.id))
    });
}

pub fn gate_from_visible(rows: &[Finding], incomplete: bool) -> String {
    let mut gate = GATE_LIMPO;
    if rows.iter().any(|row| row.status == "FAIL") {
        gate = GATE_BLOQUEADO;
    } else if rows.iter().any(|row| row.status == "WARN") {
        gate = GATE_ATENCAO;
    }
    if incomplete && gate_rank(gate) < gate_rank(GATE_PARCIAL) {
        return GATE_PARCIAL.to_string();
    }
    gate.to_string()
}

pub fn module_gate(scan: &ModuleScan, visible: &[Finding]) -> String {
    if !scan.ok {
        return GATE_PARCIAL.to_string();
    }
    gate_from_visible(visible, false)
}

pub fn count_status(rows: &[Finding], status: &str) -> u32 {
    rows.iter().filter(|row| row.status == status).count() as u32
}
