"""Static scenario diagnostics for pre-dispatch eligibility checks."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .models import Incident, Priority, ResponseUnit, UnitStatus


@dataclass(frozen=True, slots=True)
class IncidentEligibility:
    """Static capability eligibility for one incident."""

    incident_id: str
    priority: str
    eligible_unit_count: int
    reason: str | None
    uncovered_capabilities: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "incident_id": self.incident_id,
            "priority": self.priority,
            "eligible_unit_count": self.eligible_unit_count,
            "eligible": self.eligible_unit_count > 0,
            "reason": self.reason,
            "uncovered_capabilities": list(self.uncovered_capabilities),
        }


@dataclass(frozen=True, slots=True)
class ScenarioDiagnostics:
    """Deterministic, non-operational diagnostics for a validated scenario."""

    incident_checks: tuple[IncidentEligibility, ...]
    priority_counts: dict[str, int]
    unit_status_counts: dict[str, int]
    available_unit_count: int
    total_unit_count: int
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        eligible_count = sum(check.eligible_unit_count > 0 for check in self.incident_checks)
        incident_count = len(self.incident_checks)
        eligibility_percent = (
            round(eligible_count * 100 / incident_count, 2) if incident_count else None
        )
        unavailable_count = incident_count - eligible_count
        return {
            "schema_valid": True,
            "assessment_scope": (
                "Static per-incident capability eligibility only. This report does not "
                "model competition for units across incidents, travel time, road routing, "
                "dispatch policy, or operational readiness."
            ),
            "summary": {
                "incident_count": incident_count,
                "unit_count": self.total_unit_count,
                "available_unit_count": self.available_unit_count,
                "busy_unit_count": self.unit_status_counts[UnitStatus.BUSY.value],
                "offline_unit_count": self.unit_status_counts[UnitStatus.OFFLINE.value],
                "individually_eligible_incident_count": eligible_count,
                "incidents_without_eligible_unit_count": unavailable_count,
                "static_eligibility_percent": eligibility_percent,
            },
            "priority_counts": dict(self.priority_counts),
            "unit_status_counts": dict(self.unit_status_counts),
            "incident_checks": [check.to_dict() for check in self.incident_checks],
            "warnings": list(self.warnings),
        }


def _check_unique_identifiers(
    incidents: list[Incident], units: list[ResponseUnit]
) -> None:
    incident_ids = [incident.incident_id for incident in incidents]
    if len(incident_ids) != len(set(incident_ids)):
        raise ValueError("duplicate incident_id values are not allowed")
    unit_ids = [unit.unit_id for unit in units]
    if len(unit_ids) != len(set(unit_ids)):
        raise ValueError("duplicate unit_id values are not allowed")


def analyze_scenario(
    incidents: Iterable[Incident], units: Iterable[ResponseUnit]
) -> ScenarioDiagnostics:
    """Check static per-incident unit eligibility without creating assignments.

    An incident is eligible when at least one available unit independently has
    every required capability. This check deliberately does not reserve units or
    model contention between incidents; use plan_dispatch for assignment planning.
    """
    incident_list = list(incidents)
    unit_list = list(units)
    if any(not isinstance(item, Incident) for item in incident_list):
        raise TypeError("incidents must contain only Incident objects")
    if any(not isinstance(item, ResponseUnit) for item in unit_list):
        raise TypeError("units must contain only ResponseUnit objects")
    _check_unique_identifiers(incident_list, unit_list)

    available_units = [
        unit for unit in unit_list if unit.status is UnitStatus.AVAILABLE
    ]
    status_counts = {
        status.value: sum(unit.status is status for unit in unit_list)
        for status in UnitStatus
    }
    priority_counts = {
        priority.value: sum(incident.priority is priority for incident in incident_list)
        for priority in Priority
    }

    checks: list[IncidentEligibility] = []
    for incident in incident_list:
        required = set(incident.required_capabilities)
        eligible_count = sum(required.issubset(unit.capabilities) for unit in available_units)
        uncovered = tuple(
            sorted(
                capability
                for capability in required
                if not any(capability in unit.capabilities for unit in available_units)
            )
        )
        if eligible_count:
            reason = None
        elif not available_units:
            reason = "no_available_units"
        else:
            reason = "no_single_unit_satisfies_all_required_capabilities"
        checks.append(
            IncidentEligibility(
                incident_id=incident.incident_id,
                priority=incident.priority.value,
                eligible_unit_count=eligible_count,
                reason=reason,
                uncovered_capabilities=uncovered,
            )
        )

    eligible_count = sum(check.eligible_unit_count > 0 for check in checks)
    without_eligible = len(checks) - eligible_count
    warnings: list[str] = []
    if checks and not available_units:
        warnings.append("No response units are marked available.")
    if without_eligible:
        warnings.append(
            f"{without_eligible} incident(s) have no individually eligible available unit."
        )

    return ScenarioDiagnostics(
        incident_checks=tuple(checks),
        priority_counts=priority_counts,
        unit_status_counts=status_counts,
        available_unit_count=len(available_units),
        total_unit_count=len(unit_list),
        warnings=tuple(warnings),
    )
