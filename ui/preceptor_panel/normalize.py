"""Normalize module snapshots into a single Overview table and aggregate gate."""

from __future__ import annotations

from preceptor_panel.model import (
    GATE_RANK,
    SEVERITY_RANK,
    STATUS_RANK,
    ModuleSnapshot,
    PanelFinding,
)


def sort_findings(rows: list[PanelFinding]) -> list[PanelFinding]:
    return sorted(
        rows,
        key=lambda row: (
            STATUS_RANK.get(row.status, 9),
            SEVERITY_RANK.get(row.severity, 9),
            row.module,
            row.id,
        ),
    )


def overview_findings(snapshots: dict[str, ModuleSnapshot | None]) -> list[PanelFinding]:
    rows: list[PanelFinding] = []
    for key in ("security", "performance", "drivers"):
        snap = snapshots.get(key)
        if snap is None or not snap.ok:
            continue
        rows.extend(snap.findings)
    return sort_findings(rows)


def aggregate_gate(snapshots: dict[str, ModuleSnapshot | None]) -> str:
    worst = "LIMPO"
    worst_rank = GATE_RANK[worst]
    incomplete = False
    for key in ("security", "performance", "drivers"):
        snap = snapshots.get(key)
        if snap is None or not snap.ok:
            incomplete = True
            continue
        rank = GATE_RANK.get(snap.gate, 1)
        gate = snap.gate if snap.gate in GATE_RANK else "PARCIAL"
        rank = GATE_RANK.get(gate, 1)
        if rank > worst_rank:
            worst = gate
            worst_rank = rank
    if incomplete and worst_rank < GATE_RANK["PARCIAL"]:
        return "PARCIAL"
    return worst


def count_status(rows: list[PanelFinding], status: str) -> int:
    return sum(1 for row in rows if row.status == status)
