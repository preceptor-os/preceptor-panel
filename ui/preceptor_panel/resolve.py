"""Resolve local engine binaries. Home comes from Path.home(), never a hardcoded user path."""

from __future__ import annotations

import ipaddress
import os
import re
import shutil
from pathlib import Path

ENGINE_SPECS = {
    "cve": {
        "name": "preceptor-cve-center",
        "env": "PRECEPTOR_CVE_ENGINE",
        "repo": "preceptor-cve-center",
    },
    "perf": {
        "name": "preceptor-perf-center",
        "env": "PRECEPTOR_PERF_ENGINE",
        "repo": "preceptor-perf-center",
    },
    "drivers": {
        "name": "preceptor-drivers",
        "env": "PRECEPTOR_DRIVERS_ENGINE",
        "repo": "preceptor-drivers",
    },
}

SECURITY_CENTER_NAME = "preceptor-security-center"
SECURITY_CENTER_ENV = "PRECEPTOR_SECURITY_CENTER"

_URL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")
_IPV4_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")


def panel_repo_root(launcher: Path | None = None) -> Path:
    if launcher is not None:
        return launcher.resolve().parent.parent
    here = Path(__file__).resolve()
    # ui/preceptor_panel/resolve.py -> ui/ -> repo root
    return here.parent.parent.parent


def _is_rfc1918(ip: ipaddress.IPv4Address) -> bool:
    packed = int(ip)
    if (packed >> 24) == 10:
        return True
    if (packed & 0xFFF00000) == 0xAC100000:
        return True
    if (packed >> 16) == 0xC0A8:
        return True
    return False


def looks_like_url(value: str) -> bool:
    text = value.strip()
    if _URL_RE.match(text):
        return True
    if text.startswith("//"):
        return True
    return False


def contains_rfc1918(value: str) -> bool:
    for match in _IPV4_RE.finditer(value):
        try:
            addr = ipaddress.IPv4Address(match.group(1))
        except ipaddress.AddressValueError:
            continue
        if _is_rfc1918(addr):
            return True
    return False


def _expand_local(value: str) -> Path:
    expanded = os.path.expandvars(os.path.expanduser(value.strip()))
    return Path(expanded)


def _is_executable_file(path: Path) -> bool:
    try:
        return path.is_file() and os.access(path, os.X_OK)
    except OSError:
        return False


def validate_env_engine(value: str) -> Path | None:
    if not value or not value.strip():
        return None
    if looks_like_url(value) or contains_rfc1918(value):
        return None
    path = _expand_local(value)
    if not path.is_absolute():
        return None
    if contains_rfc1918(str(path)):
        return None
    if _is_executable_file(path):
        return path
    return None


def _first_executable(candidates: list[Path]) -> Path | None:
    for candidate in candidates:
        if looks_like_url(str(candidate)) or contains_rfc1918(str(candidate)):
            continue
        if _is_executable_file(candidate):
            return candidate
    return None


def resolve_named_binary(
    name: str,
    env_key: str,
    repo_name: str | None,
    launcher: Path | None = None,
) -> str | None:
    env_val = os.environ.get(env_key)
    if env_val is not None and env_val.strip():
        accepted = validate_env_engine(env_val)
        return str(accepted) if accepted is not None else None

    root = panel_repo_root(launcher)
    candidates: list[Path] = []
    if repo_name:
        candidates.append(root.parent / repo_name / "target" / "release" / name)
        # Relative to the launcher: ../../../<repo>/target/release/<name>
        if launcher is not None:
            candidates.append(
                launcher.resolve().parent.parent.parent / repo_name / "target" / "release" / name
            )
    candidates.extend(
        [
            Path("/usr/bin") / name,
            Path("/usr/local/bin") / name,
            Path.home() / ".local" / "bin" / name,
        ]
    )
    found = _first_executable(candidates)
    if found is not None:
        return str(found)
    which = shutil.which(name)
    if which and not looks_like_url(which) and not contains_rfc1918(which):
        which_path = Path(which)
        if _is_executable_file(which_path):
            return str(which_path)
    return None


def resolve_engine(module: str, launcher: Path | None = None) -> str | None:
    spec = ENGINE_SPECS[module]
    return resolve_named_binary(spec["name"], spec["env"], spec["repo"], launcher)


def resolve_all_engines(launcher: Path | None = None) -> dict[str, str | None]:
    return {key: resolve_engine(key, launcher) for key in ENGINE_SPECS}


def resolve_security_center(launcher: Path | None = None) -> str | None:
    return resolve_named_binary(
        SECURITY_CENTER_NAME,
        SECURITY_CENTER_ENV,
        None,
        launcher,
    )
