"""Panel entities. No Qt, no subprocess."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


GATE_RANK = {
    "BLOQUEADO": 3,
    "ATENCAO": 2,
    "PARCIAL": 1,
    "LIMPO": 0,
}

STATUS_RANK = {"FAIL": 0, "WARN": 1, "PASS": 2}

SEVERITY_RANK = {
    "CRITICAL": 0,
    "HIGH": 1,
    "MEDIUM": 2,
    "LOW": 3,
    "INFO": 4,
}

DRIVERS_GATE = {"FAIL": "BLOQUEADO", "WARN": "ATENCAO", "PASS": "LIMPO"}


class SchemaError(ValueError):
    """Fail-closed schema refusal."""


def require_object_items(items: object, label: str) -> list[dict]:
    if not isinstance(items, list):
        raise SchemaError(f"{label} is missing or not a list")
    objects: list[dict] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise SchemaError(f"{label}[{index}] is not an object")
        objects.append(item)
    return objects


@dataclass(frozen=True)
class PanelFinding:
    module: str
    id: str
    status: str
    severity: str
    title: str
    detail: str
    recommendation: str

    def as_row(self) -> dict[str, str]:
        return {
            "module": self.module,
            "id": self.id,
            "status": self.status,
            "severity": self.severity,
            "title": self.title,
            "detail": self.detail,
            "recommendation": self.recommendation,
        }


@dataclass
class ModuleSnapshot:
    module: str
    schema_ok: bool
    gate: str
    findings: list[PanelFinding] = field(default_factory=list)
    kpis: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    engine_path: str | None = None

    @property
    def ok(self) -> bool:
        return self.schema_ok and self.error is None
