"""Locked scan and apply argv. No process execution."""

from __future__ import annotations

TIMEOUTS = {
    "cve_scan": 90,
    "perf_scan": 30,
    "drivers_scan": 30,
    "drivers_lookup": 30,
    "drivers_plan": 30,
    "perf_apply": 180,
    "perf_revert": 180,
    "drivers_apply": 180,
}


def cve_scan_argv(engine: str) -> list[str]:
    return [engine, "scan", "--json"]


def perf_scan_argv(engine: str) -> list[str]:
    return [engine, "scan", "--json"]


def _drivers_lang_flags(lang: str | None) -> list[str]:
    if lang in {"pt", "en", "es"}:
        return ["--lang", lang]
    return []


def drivers_scan_argv(engine: str, lang: str | None = None) -> list[str]:
    return [engine, "--offline", "--json", *_drivers_lang_flags(lang), "scan"]


def drivers_lookup_argv(engine: str, lang: str | None = None) -> list[str]:
    return [engine, "--offline", "--json", *_drivers_lang_flags(lang), "lookup"]


def drivers_plan_argv(engine: str, lang: str | None = None) -> list[str]:
    return [engine, "--offline", "--json", *_drivers_lang_flags(lang), "plan"]


def perf_apply_argv(engine: str) -> list[str]:
    return [engine, "apply", "--confirm"]


def perf_revert_argv(engine: str) -> list[str]:
    return [engine, "revert", "--confirm"]


def drivers_apply_argv(engine: str, lang: str | None = None) -> list[str]:
    return [engine, "--offline", "--json", *_drivers_lang_flags(lang), "apply", "--yes"]


def security_center_argv(binary: str) -> list[str]:
    return [binary]
