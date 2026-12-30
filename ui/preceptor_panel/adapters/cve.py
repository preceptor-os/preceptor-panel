"""CVE adapter. schema_version must be the JSON string 1.0.0."""

from __future__ import annotations

from typing import Any

from preceptor_panel.model import ModuleSnapshot, PanelFinding, SchemaError, require_object_items

CVE_SCHEMA = "1.0.0"


def _require_cve_schema(data: object) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise SchemaError("CVE JSON root is not an object")
    version = data.get("schema_version")
    if type(version) is not str or version != CVE_SCHEMA:
        raise SchemaError(f"CVE schema_version refused: {version!r}")
    require_object_items(data.get("findings"), "CVE findings")
    if "health_checks" in data:
        require_object_items(data.get("health_checks"), "CVE health_checks")
    if not isinstance(data.get("summary"), dict):
        raise SchemaError("CVE summary is missing or not an object")
    return data


def _finding_status(severity: str, is_kev: bool) -> str:
    sev = (severity or "").upper()
    if sev in {"CRITICAL", "HIGH"} or is_kev:
        return "FAIL"
    if sev in {"MEDIUM", "LOW"}:
        return "WARN"
    return "PASS"


def _health_severity(status: str) -> str:
    st = (status or "").upper()
    if st == "PASS":
        return "INFO"
    if st == "WARN":
        return "MEDIUM"
    if st == "FAIL":
        return "HIGH"
    return "INFO"


def adapt_cve(data: object) -> ModuleSnapshot:
    report = _require_cve_schema(data)
    findings: list[PanelFinding] = []
    for item in require_object_items(report.get("findings"), "CVE findings"):
        severity = str(item.get("severity") or "INFO")
        is_kev = bool(item.get("is_kev"))
        findings.append(
            PanelFinding(
                module="security",
                id=str(item.get("id") or ""),
                status=_finding_status(severity, is_kev),
                severity=severity,
                title=str(item.get("title") or item.get("id") or ""),
                detail=str(item.get("evidence") or ""),
                recommendation=str(item.get("remediation") or ""),
            )
        )
    for item in require_object_items(report.get("health_checks") or [], "CVE health_checks"):
        status = str(item.get("status") or "PASS").upper()
        findings.append(
            PanelFinding(
                module="security",
                id=str(item.get("id") or ""),
                status=status if status in {"PASS", "WARN", "FAIL"} else "WARN",
                severity=_health_severity(status),
                title=str(item.get("name") or item.get("id") or ""),
                detail=str(item.get("detail") or ""),
                recommendation=str(item.get("remediation") or ""),
            )
        )
    summary = report["summary"]
    gate = str(summary.get("gate_status") or "PARCIAL")
    kpis = {
        "gate": gate,
        "critical_count": int(summary.get("critical_count") or 0),
        "kev_count": int(summary.get("kev_count") or 0),
        "high_count": int(summary.get("high_count") or 0),
        "finding_count": len(report.get("findings") or []),
        "health_fail": int(summary.get("health_fail") or 0),
        "health_warn": int(summary.get("health_warn") or 0),
        "health_pass": int(summary.get("health_pass") or 0),
        "generated_at": report.get("generated_at"),
        "scan_duration_ms": report.get("scan_duration_ms"),
        "host": (report.get("host") or {}).get("hostname") if isinstance(report.get("host"), dict) else None,
    }
    return ModuleSnapshot(
        module="security",
        schema_ok=True,
        gate=gate,
        findings=findings,
        kpis=kpis,
        raw=report,
    )
