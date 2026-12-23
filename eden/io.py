"""Strict scenario file loading with bounded reads and schema validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import Incident, ResponseUnit

MAX_SCENARIO_BYTES = 1_000_000
SCENARIO_FIELDS = frozenset({"incidents", "units"})
INCIDENT_FIELDS = frozenset(
    {
        "incident_id",
        "latitude",
        "longitude",
        "priority",
        "required_capabilities",
        "created_at",
        "description",
    }
)
UNIT_FIELDS = frozenset(
    {
        "unit_id",
        "latitude",
        "longitude",
        "capabilities",
        "speed_kph",
        "prep_time_minutes",
        "status",
    }
)


class _ScenarioJSONError(ValueError):
    """Raised when JSON uses ambiguous or non-standard constructs."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _ScenarioJSONError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise _ScenarioJSONError(f"non-standard numeric constant is not allowed: {value}")


def _reject_unknown_fields(data: dict[str, Any], allowed: frozenset[str], context: str) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        names = ", ".join(repr(name) for name in unknown)
        raise ValueError(f"{context} contains unknown field(s): {names}")


def scenario_from_dict(payload: Any) -> tuple[list[Incident], list[ResponseUnit]]:
    if not isinstance(payload, dict):
        raise ValueError("scenario root must be a JSON object")
    _reject_unknown_fields(payload, SCENARIO_FIELDS, "scenario")

    incidents_data = payload.get("incidents")
    units_data = payload.get("units")
    if not isinstance(incidents_data, list):
        raise ValueError("scenario 'incidents' must be a list")
    if not isinstance(units_data, list):
        raise ValueError("scenario 'units' must be a list")

    incidents: list[Incident] = []
    for index, item in enumerate(incidents_data):
        context = f"incidents[{index}]"
        if isinstance(item, dict):
            _reject_unknown_fields(item, INCIDENT_FIELDS, context)
        try:
            incidents.append(Incident.from_dict(item))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{context}: {exc}") from exc

    units: list[ResponseUnit] = []
    for index, item in enumerate(units_data):
        context = f"units[{index}]"
        if isinstance(item, dict):
            _reject_unknown_fields(item, UNIT_FIELDS, context)
        try:
            units.append(ResponseUnit.from_dict(item))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{context}: {exc}") from exc

    return incidents, units


def load_scenario(path: str | Path) -> tuple[list[Incident], list[ResponseUnit]]:
    """Load JSON without trusting file metadata or ambiguous parser behavior."""
    scenario_path = Path(path)
    try:
        with scenario_path.open("rb") as stream:
            raw_content = stream.read(MAX_SCENARIO_BYTES + 1)
    except OSError as exc:
        raise ValueError(f"cannot access scenario file: {scenario_path}") from exc

    if len(raw_content) > MAX_SCENARIO_BYTES:
        raise ValueError(f"scenario file exceeds {MAX_SCENARIO_BYTES} bytes")

    try:
        content = raw_content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"scenario file is not valid UTF-8: {scenario_path}") from exc

    try:
        payload = json.loads(
            content,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"cannot read valid UTF-8 JSON scenario {scenario_path}: "
            f"{exc.msg} at line {exc.lineno}, column {exc.colno}"
        ) from exc
    except _ScenarioJSONError as exc:
        raise ValueError(f"invalid JSON scenario {scenario_path}: {exc}") from exc
    except RecursionError as exc:
        raise ValueError(f"scenario JSON nesting is too deep: {scenario_path}") from exc
    except ValueError as exc:
        raise ValueError(f"cannot parse scenario JSON {scenario_path}: {exc}") from exc

    return scenario_from_dict(payload)
