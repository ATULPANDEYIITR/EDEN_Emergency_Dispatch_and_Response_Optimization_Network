"""Scenario file loading with bounded input size and explicit validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import Incident, ResponseUnit

MAX_SCENARIO_BYTES = 1_000_000


def scenario_from_dict(payload: Any) -> tuple[list[Incident], list[ResponseUnit]]:
    if not isinstance(payload, dict):
        raise ValueError("scenario root must be a JSON object")
    incidents_data = payload.get("incidents")
    units_data = payload.get("units")
    if not isinstance(incidents_data, list):
        raise ValueError("scenario 'incidents' must be a list")
    if not isinstance(units_data, list):
        raise ValueError("scenario 'units' must be a list")
    incidents = [Incident.from_dict(item) for item in incidents_data]
    units = [ResponseUnit.from_dict(item) for item in units_data]
    return incidents, units


def load_scenario(path: str | Path) -> tuple[list[Incident], list[ResponseUnit]]:
    scenario_path = Path(path)
    try:
        size = scenario_path.stat().st_size
    except OSError as exc:
        raise ValueError(f"cannot access scenario file: {scenario_path}") from exc
    if size > MAX_SCENARIO_BYTES:
        raise ValueError(f"scenario file exceeds {MAX_SCENARIO_BYTES} bytes")
    try:
        payload = json.loads(scenario_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid UTF-8 JSON scenario: {scenario_path}") from exc
    return scenario_from_dict(payload)
