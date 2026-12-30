"""Perf adapter. schema_version must be the JSON string 1.0.0 and scan is read_only."""

from __future__ import annotations

from typing import Any

from preceptor_panel.model import ModuleSnapshot, PanelFinding, SchemaError, require_object_items

PERF_SCHEMA = "1.0.0"


def _require_perf_schema(data: object, *, scan: bool) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise SchemaError("Perf JSON root is not an object")
    version = data.get("schema_version")
    if type(version) is not str or version != PERF_SCHEMA:
        raise SchemaError(f"Perf schema_version refused: {version!r}")
    require_object_items(data.get("findings"), "Perf findings")
    if not isinstance(data.get("summary"), dict):
        raise SchemaError("Perf summary is missing or not an object")
    if scan and data.get("read_only") is not True:
        raise SchemaError("Perf scan refused: read_only is not true")
    return data


def adapt_perf(data: object, *, scan: bool = True) -> ModuleSnapshot:
    report = _require_perf_schema(data, scan=scan)
    findings: list[PanelFinding] = []
    for item in require_object_items(report.get("findings"), "Perf findings"):
        findings.append(
            PanelFinding(
                module="performance",
                id=str(item.get("id") or ""),
                status=str(item.get("status") or "WARN"),
                severity=str(item.get("severity") or "INFO"),
                title=str(item.get("title") or item.get("id") or ""),
                detail=str(item.get("evidence") or ""),
                recommendation=str(item.get("recommendation") or ""),
            )
        )
    summary = report["summary"]
    gate = str(summary.get("gate_status") or "PARCIAL")
    plan = report.get("plan") if isinstance(report.get("plan"), dict) else {}
    helper_fail = plan.get("helper_trusted") is False
    for item in report.get("findings") or []:
        if isinstance(item, dict) and item.get("id") == "perf_helper" and item.get("status") == "FAIL":
            helper_fail = True
    kpis = {
        "gate": gate,
        "pass_count": int(summary.get("pass_count") or 0),
        "warn_count": int(summary.get("warn_count") or 0),
        "fail_count": int(summary.get("fail_count") or 0),
        "finding_count": len(findings),
        "helper_trusted": plan.get("helper_trusted"),
        "helper_fail": helper_fail,
        "reboot_required": plan.get("reboot_required"),
        "host": (report.get("host") or {}).get("hostname") if isinstance(report.get("host"), dict) else None,
        "profile": (report.get("host") or {}).get("resolved_profile")
        if isinstance(report.get("host"), dict)
        else None,
    }
    return ModuleSnapshot(
        module="performance",
        schema_ok=True,
        gate=gate,
        findings=findings,
        kpis=kpis,
        raw=report,
    )
