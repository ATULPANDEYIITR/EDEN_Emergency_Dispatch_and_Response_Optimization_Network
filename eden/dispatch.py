"""Priority-aware, minimum-cost matching for emergency response unit allocation."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from heapq import heappop, heappush

from .models import Incident, ResponseUnit, UnitStatus

EARTH_RADIUS_KM = 6371.0088
MAX_PRIORITY_TIER_INCIDENTS = 500
MAX_MATCHING_EDGES = 50_000
ETA_PRECISION_MICROSECONDS = 60_000_000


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


@dataclass(slots=True)
class _ResidualEdge:
    destination: int
    reverse_index: int
    capacity: int
    cost: int


def _validate_unique_ids(
    items: Iterable[Incident] | Iterable[ResponseUnit], field: str
) -> None:
    identifiers = [getattr(item, field) for item in items]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError(f"duplicate {field} values are not allowed")


def _minimum_cost_maximum_matching(
    candidates: list[list[tuple[int, float, float, float]]],
    unit_count: int,
) -> dict[int, tuple[int, float, float, float]]:
    """Maximise matches, then minimise total ETA using successive shortest paths.

    Candidate tuples contain (unit_index, distance_km, travel_minutes, total_minutes).
    Costs use integer microseconds so shortest-path comparisons remain deterministic.
    """
    incident_count = len(candidates)
    if incident_count == 0 or unit_count == 0:
        return {}

    max_matches = min(incident_count, unit_count)
    age_base = 1 << incident_count
    incident_tie_scale = max_matches * max(1, unit_count) + 1
    max_secondary_cost = max_matches * (
        age_base * incident_tie_scale + max(0, unit_count - 1)
    )
    eta_cost_scale = max_secondary_cost + 1

    source = 0
    incident_offset = 1
    unit_offset = incident_offset + incident_count
    sink = unit_offset + unit_count
    graph: list[list[_ResidualEdge]] = [[] for _ in range(sink + 1)]

    def add_edge(start: int, end: int, cost: int) -> _ResidualEdge:
        forward = _ResidualEdge(end, len(graph[end]), 1, cost)
        reverse = _ResidualEdge(start, len(graph[start]), 0, -cost)
        graph[start].append(forward)
        graph[end].append(reverse)
        return forward

    for incident_index in range(incident_count):
        add_edge(source, incident_offset + incident_index, 0)
    for unit_index in range(unit_count):
        add_edge(unit_offset + unit_index, sink, 0)

    edge_references: list[
        tuple[int, int, _ResidualEdge, float, float, float]
    ] = []
    for incident_index, row in enumerate(candidates):
        for unit_index, distance, travel_minutes, total_minutes in row:
            eta_microseconds_value = total_minutes * ETA_PRECISION_MICROSECONDS
            if not math.isfinite(eta_microseconds_value):
                raise ValueError("estimated response time exceeds the supported numeric range")
            eta_microseconds = int(round(eta_microseconds_value))
            age_penalty = age_base - (1 << (incident_count - incident_index - 1))
            tie_cost = age_penalty * incident_tie_scale + unit_index
            edge_cost = eta_microseconds * eta_cost_scale + tie_cost
            edge = add_edge(
                incident_offset + incident_index,
                unit_offset + unit_index,
                edge_cost,
            )
            edge_references.append(
                (incident_index, unit_index, edge, distance, travel_minutes, total_minutes)
            )

    potentials = [0] * len(graph)
    while True:
        distances: list[int | None] = [None] * len(graph)
        previous_node = [-1] * len(graph)
        previous_edge = [-1] * len(graph)
        distances[source] = 0
        queue: list[tuple[int, int]] = [(0, source)]

        while queue:
            current_distance, node = heappop(queue)
            if current_distance != distances[node]:
                continue
            for edge_index, edge in enumerate(graph[node]):
                if edge.capacity == 0:
                    continue
                reduced_cost = edge.cost + potentials[node] - potentials[edge.destination]
                next_distance = current_distance + reduced_cost
                existing_distance = distances[edge.destination]
                if existing_distance is None or next_distance < existing_distance:
                    distances[edge.destination] = next_distance
                    previous_node[edge.destination] = node
                    previous_edge[edge.destination] = edge_index
                    heappush(queue, (next_distance, edge.destination))

        if distances[sink] is None:
            break

        for node, distance in enumerate(distances):
            if distance is not None:
                potentials[node] += distance

        node = sink
        while node != source:
            parent = previous_node[node]
            edge = graph[parent][previous_edge[node]]
            edge.capacity -= 1
            graph[node][edge.reverse_index].capacity += 1
            node = parent

    selected: dict[int, tuple[int, float, float, float]] = {}
    for incident_index, unit_index, edge, distance, travel, total in edge_references:
        if edge.capacity == 0:
            selected[incident_index] = (unit_index, distance, travel, total)
    return selected


def plan_dispatch(
    incidents: Iterable[Incident], units: Iterable[ResponseUnit]
) -> DispatchPlan:
    """Allocate units by priority tier with maximum coverage and minimum total ETA.

    P1 incidents are matched before P2, then P3 and P4. Within each priority tier,
    the solver first maximises the number of incidents assigned, then minimises
    aggregate ETA. Equal-cost choices prefer the lexicographically oldest incident
    subset, then stable unit ordering for repeatable assignments.
    This is an assignment optimiser, not a road-network vehicle-routing solver.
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
    available_units = sorted(
        (unit for unit in unit_list if unit.status is UnitStatus.AVAILABLE),
        key=lambda unit: unit.unit_id,
    )
    used_unit_ids: set[str] = set()
    assignments_by_id: dict[str, DispatchAssignment] = {}

    priorities = sorted({incident.priority.rank for incident in incident_list})
    for priority_rank in priorities:
        tier_incidents = [
            incident for incident in incident_list if incident.priority.rank == priority_rank
        ]
        if len(tier_incidents) > MAX_PRIORITY_TIER_INCIDENTS:
            raise ValueError(
                f"priority tier contains more than {MAX_PRIORITY_TIER_INCIDENTS} incidents"
            )

        eligible_units = [
            unit for unit in available_units if unit.unit_id not in used_unit_ids
        ]
        if not eligible_units:
            continue

        unit_capabilities = [set(unit.capabilities) for unit in eligible_units]
        candidates: list[list[tuple[int, float, float, float]]] = []
        candidate_count = 0

        for incident in tier_incidents:
            required = set(incident.required_capabilities)
            row: list[tuple[int, float, float, float]] = []
            for unit_index, unit in enumerate(eligible_units):
                if not required.issubset(unit_capabilities[unit_index]):
                    continue
                distance = haversine_km(
                    incident.latitude, incident.longitude, unit.latitude, unit.longitude
                )
                try:
                    travel_minutes = distance / unit.speed_kph * 60
                except OverflowError as exc:
                    raise ValueError(
                        f"estimated response time is not finite for incident "
                        f"{incident.incident_id} and unit {unit.unit_id}"
                    ) from exc
                total_minutes = travel_minutes + unit.prep_time_minutes
                if not math.isfinite(travel_minutes) or not math.isfinite(total_minutes):
                    raise ValueError(
                        f"estimated response time is not finite for incident "
                        f"{incident.incident_id} and unit {unit.unit_id}"
                    )
                row.append((unit_index, distance, travel_minutes, total_minutes))
                candidate_count += 1
                if candidate_count > MAX_MATCHING_EDGES:
                    raise ValueError(
                        f"priority tier exceeds the {MAX_MATCHING_EDGES} eligible-pair limit"
                    )
            candidates.append(row)

        selected = _minimum_cost_maximum_matching(candidates, len(eligible_units))
        for incident_index, (unit_index, distance, travel, total) in selected.items():
            incident = tier_incidents[incident_index]
            unit = eligible_units[unit_index]
            used_unit_ids.add(unit.unit_id)
            assignments_by_id[incident.incident_id] = DispatchAssignment(
                incident_id=incident.incident_id,
                unit_id=unit.unit_id,
                priority=incident.priority.value,
                distance_km=distance,
                estimated_travel_minutes=travel,
                estimated_total_minutes=total,
            )

    assignments = tuple(
        assignments_by_id[incident.incident_id]
        for incident in incident_list
        if incident.incident_id in assignments_by_id
    )
    unassigned = tuple(
        incident.incident_id
        for incident in incident_list
        if incident.incident_id not in assignments_by_id
    )
    return DispatchPlan(assignments, unassigned)
