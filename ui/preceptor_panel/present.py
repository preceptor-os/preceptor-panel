"""Qt-free presentation: finding detail blocks and numbered plans."""

from __future__ import annotations

from typing import Any

from preceptor_panel.i18n import t
from preceptor_panel.model import PanelFinding

MODULE_LABEL_KEYS = {
    "security": "module_security",
    "performance": "module_performance",
    "drivers": "module_drivers",
}


def module_label(locale: str, module: str) -> str:
    key = MODULE_LABEL_KEYS.get(module)
    return t(locale, key) if key else module


def yn(locale: str, value: object) -> str:
    if value is True:
        return t(locale, "yes")
    if value is False:
        return t(locale, "no")
    return "—"


def format_finding_detail(item: PanelFinding, locale: str) -> str:
    evidence = item.detail.strip() or "—"
    recommendation = item.recommendation.strip() or "—"
    return "\n".join(
        [
            item.title,
            "",
            f"{t(locale, 'detail_status')}  {item.status}      {t(locale, 'detail_severity')}  {item.severity}",
            f"{t(locale, 'col_module')}  {module_label(locale, item.module)}      {t(locale, 'col_id')}  {item.id}",
            "",
            t(locale, "detail_evidence"),
            evidence,
            "",
            t(locale, "col_reco"),
            recommendation,
        ]
    )


def _numbered_steps(steps: object) -> list[str]:
    lines: list[str] = []
    if not isinstance(steps, list):
        return lines
    for index, step in enumerate(steps, start=1):
        if isinstance(step, dict):
            order = step.get("order") or index
            detail = str(step.get("detail") or step.get("id") or "").strip()
            if detail:
                lines.append(f"{order}. {detail}")
            continue
        text = str(step).strip()
        if not text:
            continue
        if text[:1].isdigit() and (". " in text[:4] or ") " in text[:4]):
            lines.append(text)
        else:
            lines.append(f"{index}. {text}")
    return lines


def render_security_plan(plan: dict[str, Any], locale: str) -> str:
    if not plan:
        return t(locale, "plan_empty")
    lines = [
        t(
            locale,
            "plan_cve_lead",
            helper=yn(locale, plan.get("helper_installed")),
            upgrade=yn(locale, plan.get("full_upgrade_required")),
            reboot=yn(locale, plan.get("reboot_recommended")),
        ),
        "",
    ]
    note = str(plan.get("warning_note") or "").strip()
    if note:
        lines.append(note)
        lines.append("")
    steps = _numbered_steps(plan.get("steps"))
    if steps:
        lines.extend(steps)
    safe = str(plan.get("safe_command") or "").strip()
    if safe:
        lines.append("")
        lines.append(t(locale, "plan_safe_command", cmd=safe))
    return "\n".join(lines).strip()


def render_perf_plan(plan: dict[str, Any], locale: str, *, helper_fail: bool = False) -> str:
    if not plan:
        return t(locale, "plan_empty")
    lines = [
        t(
            locale,
            "plan_perf_lead",
            trusted=yn(locale, plan.get("helper_trusted")),
            reboot=yn(locale, plan.get("reboot_required")),
            confirm=yn(locale, plan.get("requires_confirm")),
        ),
        "",
    ]
    steps = _numbered_steps(plan.get("steps"))
    if steps:
        lines.extend(steps)
    manuals = plan.get("manual_only") or []
    if isinstance(manuals, list) and manuals:
        lines.append("")
        lines.append(t(locale, "plan_manual_only"))
        for item in manuals:
            if isinstance(item, dict):
                reco = str(item.get("recommendation") or item.get("id") or "").strip()
                if reco:
                    lines.append(f"- {reco}")
            else:
                text = str(item).strip()
                if text:
                    lines.append(f"- {text}")
    if plan.get("helper_trusted") is False or helper_fail:
        lines.append("")
        lines.append(t(locale, "apply_blocked_helper"))
    return "\n".join(lines).strip()


def render_drivers_plan(plan: dict[str, Any], locale: str) -> str:
    if not plan:
        return t(locale, "plan_need_click")
    pending = plan.get("pending_upgrades")
    pending_txt = str(pending) if pending is not None else "—"
    lines = [
        t(
            locale,
            "plan_drivers_lead",
            upgrade=yn(locale, plan.get("full_upgrade_required")),
            pending=pending_txt,
        ),
        "",
    ]
    steps = _numbered_steps(plan.get("steps"))
    if steps:
        lines.extend(steps)
    recipes = plan.get("recipes") or []
    if isinstance(recipes, list) and recipes:
        lines.append("")
        lines.append(t(locale, "plan_recipes"))
        for recipe in recipes:
            lines.append(f"- {recipe}")
    return "\n".join(lines).strip()
