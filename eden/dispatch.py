"""Deterministic, capability-aware emergency response unit allocation."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from .models import Incident, ResponseUnit, UnitStatus

EARTH_RADIUS_KM = 6371.0088


def haversine_km(
    latitude_a: float, longitude_a: float, latitude_b: float, longitude_b: float
) -> float:
    """Return great-circle distance between two validated coordinates in kilometres."""
    for value, field_name, lower, upper in (
        (latitude_a, "latitude_a", -90, 90),
        (latitude_b, "latitude_b", -90, 90),
        (longitude_a, "longitude_a", -180, 180),
        (longitude_b, "longitude_b", -180, 180),
    ):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field_name} must be a number")
        try:
            numeric_value = float(value)
        except (OverflowError, ValueError) as exc:
            message = f"{field_name} must be finite and between {lower} and {upper}"
            raise ValueError(message) from exc
        if not math.isfinite(numeric_value) or not lower <= numeric_value <= upper:
            raise ValueError(f"{field_name} must be finite and between {lower} and {upper}")
    lat_a = math.radians(float(latitude_a))
    lat_b = math.radians(float(latitude_b))
    delta_lat = lat_b - lat_a
    delta_lon = math.radians(float(longitude_b) - float(longitude_a))
    hav = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, hav)))


@dataclass(frozen=True, slots=True)
class DispatchAssignment:
    incident_id: str
    unit_id: str
    priority: str
    distance_km: float
    estimated_travel_minutes: float
    estimated_total_minutes: float

    def to_dict(self) -> dict[str, str | float]:
        return {
            "incident_id": self.incident_id,
            "unit_id": self.unit_id,
            "priority": self.priority,
            "distance_km": round(self.distance_km, 3),
            "estimated_travel_minutes": round(self.estimated_travel_minutes, 2),
            "estimated_total_minutes": round(self.estimated_total_minutes, 2),
        }


@dataclass(frozen=True, slots=True)
class DispatchPlan:
    assignments: tuple[DispatchAssignment, ...]
    unassigned_incident_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "assignments": [assignment.to_dict() for assignment in self.assignments],
            "unassigned_incident_ids": list(self.unassigned_incident_ids),
            "summary": {
                "assigned": len(self.assignments),
                "unassigned": len(self.unassigned_incident_ids),
            },
        }


def _validate_unique_ids(
    items: Iterable[Incident] | Iterable[ResponseUnit], field: str
) -> None:
    identifiers = [getattr(item, field) for item in items]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError(f"duplicate {field} values are not allowed")


def plan_dispatch(
    incidents: Iterable[Incident], units: Iterable[ResponseUnit]
) -> DispatchPlan:
    """Allocate each available unit at most once using priority then lowest ETA.

    This is a transparent greedy heuristic, not a globally optimal vehicle-routing solver.
    """
    incident_list = list(incidents)
    unit_list = list(units)
    if any(not isinstance(item, Incident) for item in incident_list):
        raise TypeError("incidents must contain only Incident objects")
    if any(not isinstance(item, ResponseUnit) for item in unit_list):
        raise TypeError("units must contain only ResponseUnit objects")
    _validate_unique_ids(incident_list, "incident_id")
    _validate_unique_ids(unit_list, "unit_id")

    incident_list.sort(
        key=lambda incident: (
            incident.priority.rank,
            datetime.fromisoformat(incident.created_at),
            incident.incident_id,
        )
    )
    available_units = [unit for unit in unit_list if unit.status is UnitStatus.AVAILABLE]
    used_unit_ids: set[str] = set()
    assignments: list[DispatchAssignment] = []
    unassigned: list[str] = []

    for incident in incident_list:
        candidates: list[tuple[float, str, float, float, ResponseUnit]] = []
        required = set(incident.required_capabilities)
        for unit in available_units:
            if unit.unit_id in used_unit_ids or not required.issubset(unit.capabilities):
                continue
            distance = haversine_km(
                incident.latitude, incident.longitude, unit.latitude, unit.longitude
            )
            travel_minutes = distance / unit.speed_kph * 60
            total_minutes = travel_minutes + unit.prep_time_minutes
            candidates.append((total_minutes, unit.unit_id, distance, travel_minutes, unit))

        if not candidates:
            unassigned.append(incident.incident_id)
            continue

        total, _, distance, travel, selected = min(candidates, key=lambda item: (item[0], item[1]))
        used_unit_ids.add(selected.unit_id)
        assignments.append(
            DispatchAssignment(
                incident_id=incident.incident_id,
                unit_id=selected.unit_id,
                priority=incident.priority.value,
                distance_km=distance,
                estimated_travel_minutes=travel,
                estimated_total_minutes=total,
            )
        )

    return DispatchPlan(tuple(assignments), tuple(unassigned))
