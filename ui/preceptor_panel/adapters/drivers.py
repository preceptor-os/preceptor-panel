"""Drivers adapter. schema_version must be the JSON integer 1."""

from __future__ import annotations

from typing import Any

from preceptor_panel.model import (
    DRIVERS_GATE,
    ModuleSnapshot,
    PanelFinding,
    SchemaError,
    require_object_items,
)


def _require_drivers_schema(data: object) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise SchemaError("Drivers JSON root is not an object")
    version = data.get("schema_version")
    if type(version) is not int or version != 1:
        raise SchemaError(f"Drivers schema_version refused: {version!r}")
    require_object_items(data.get("findings"), "Drivers findings")
    return data


def _drivers_severity(status: str) -> str:
    st = (status or "").upper()
    if st == "PASS":
        return "INFO"
    if st == "WARN":
        return "MEDIUM"
    if st == "FAIL":
        return "HIGH"
    return "INFO"


def adapt_drivers(data: object) -> ModuleSnapshot:
    report = _require_drivers_schema(data)
    findings: list[PanelFinding] = []
    for item in require_object_items(report.get("findings"), "Drivers findings"):
        status = str(item.get("severity") or "WARN").upper()
        recipe = item.get("recipe_id")
        state = item.get("state")
        if recipe:
            recommendation = str(recipe)
        else:
            recommendation = str(state or "")
        findings.append(
            PanelFinding(
                module="drivers",
                id=str(item.get("id") or ""),
                status=status if status in {"PASS", "WARN", "FAIL"} else "WARN",
                severity=_drivers_severity(status),
                title=str(item.get("id") or ""),
                detail=str(item.get("detail") or ""),
                recommendation=recommendation,
            )
        )
    raw_status = str(report.get("status") or "WARN").upper()
    gate = DRIVERS_GATE.get(raw_status, "ATENCAO")
    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    kpis = {
        "gate": gate,
        "status": raw_status,
        "pass_count": int(summary.get("passed") or 0),
        "warn_count": int(summary.get("warned") or 0),
        "fail_count": int(summary.get("failed") or 0),
        "finding_count": len(findings),
        "command": report.get("command"),
        "host": (report.get("host") or {}).get("product_version")
        if isinstance(report.get("host"), dict)
        else None,
    }
    return ModuleSnapshot(
        module="drivers",
        schema_ok=True,
        gate=gate,
        findings=findings,
        kpis=kpis,
        raw=report,
    )
