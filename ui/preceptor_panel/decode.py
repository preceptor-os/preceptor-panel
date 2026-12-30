"""JSON decode helpers, including Drivers apply dual-object stdout."""

from __future__ import annotations

import json
from typing import Any


def parse_single_object(stdout: str) -> dict[str, Any]:
    text = (stdout or "").strip()
    if not text:
        raise ValueError("empty stdout")
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("JSON root is not an object")
    return data


def parse_json_objects(stdout: str) -> list[dict[str, Any]]:
    """Decode one or more concatenated JSON objects from engine stdout."""
    text = stdout or ""
    decoder = json.JSONDecoder()
    idx = 0
    objects: list[dict[str, Any]] = []
    length = len(text)
    while idx < length:
        while idx < length and text[idx].isspace():
            idx += 1
        if idx >= length:
            break
        obj, end = decoder.raw_decode(text, idx)
        if not isinstance(obj, dict):
            raise ValueError("JSON value is not an object")
        objects.append(obj)
        idx = end
    if not objects:
        raise ValueError("no JSON object in stdout")
    return objects


def parse_drivers_apply(stdout: str) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Drivers apply writes plan JSON then apply JSON. Use the second as result."""
    objects = parse_json_objects(stdout)
    if len(objects) == 1:
        only = objects[0]
        if only.get("command") == "drivers-apply":
            return None, only
        raise ValueError("drivers apply stdout is missing the apply report")
    plan = objects[0]
    report = objects[-1]
    if report.get("command") != "drivers-apply":
        raise ValueError("second JSON object is not a drivers-apply report")
    return plan, report
