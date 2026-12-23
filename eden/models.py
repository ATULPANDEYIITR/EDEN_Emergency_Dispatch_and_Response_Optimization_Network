"""Validated domain models for EDEN dispatch planning."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any


class Priority(str, Enum):
    """Incident priority, ordered from most to least urgent."""

    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"

    @property
    def rank(self) -> int:
        return int(self.value[1])


class UnitStatus(str, Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"


def _finite_number(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a number")
    try:
        number = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{field_name} must be finite") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field_name} must be finite")
    return number


def _coordinate(value: Any, field_name: str, lower: float, upper: float) -> float:
    number = _finite_number(value, field_name)
    if not lower <= number <= upper:
        raise ValueError(f"{field_name} must be between {lower} and {upper}")
    return number


def _identifier(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _capabilities(value: Any, field_name: str) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{field_name} must be a list of strings")
    normalized: list[str] = []
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"{field_name} must contain non-empty strings")
        capability = item.strip().casefold()
        if capability in seen:
            raise ValueError(f"{field_name} contains duplicate capability: {item.strip()}")
        seen.add(capability)
        normalized.append(capability)
    return tuple(sorted(normalized))


def _timestamp(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field_name} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field_name} must include a UTC offset")
    return parsed.isoformat()


@dataclass(frozen=True, slots=True)
class Incident:
    incident_id: str
    latitude: float
    longitude: float
    priority: Priority
    required_capabilities: tuple[str, ...]
    created_at: str = "1970-01-01T00:00:00+00:00"
    description: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "incident_id", _identifier(self.incident_id, "incident_id"))
        object.__setattr__(self, "latitude", _coordinate(self.latitude, "latitude", -90, 90))
        object.__setattr__(self, "longitude", _coordinate(self.longitude, "longitude", -180, 180))
        try:
            priority = (
                self.priority
                if isinstance(self.priority, Priority)
                else Priority(self.priority)
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("priority must be one of P1, P2, P3, or P4") from exc
        object.__setattr__(self, "priority", priority)
        object.__setattr__(
            self,
            "required_capabilities",
            _capabilities(self.required_capabilities, "required_capabilities"),
        )
        object.__setattr__(self, "created_at", _timestamp(self.created_at, "created_at"))
        if not isinstance(self.description, str):
            raise ValueError("description must be a string")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Incident:
        if not isinstance(data, dict):
            raise ValueError("each incident must be a JSON object")
        try:
            return cls(
                incident_id=data["incident_id"],
                latitude=data["latitude"],
                longitude=data["longitude"],
                priority=data["priority"],
                required_capabilities=data["required_capabilities"],
                created_at=data.get("created_at", "1970-01-01T00:00:00+00:00"),
                description=data.get("description", ""),
            )
        except KeyError as exc:
            raise ValueError(f"incident is missing required field: {exc.args[0]}") from exc


@dataclass(frozen=True, slots=True)
class ResponseUnit:
    unit_id: str
    latitude: float
    longitude: float
    capabilities: tuple[str, ...]
    speed_kph: float = 40.0
    prep_time_minutes: float = 0.0
    status: UnitStatus = UnitStatus.AVAILABLE

    def __post_init__(self) -> None:
        object.__setattr__(self, "unit_id", _identifier(self.unit_id, "unit_id"))
        object.__setattr__(self, "latitude", _coordinate(self.latitude, "latitude", -90, 90))
        object.__setattr__(self, "longitude", _coordinate(self.longitude, "longitude", -180, 180))
        object.__setattr__(self, "capabilities", _capabilities(self.capabilities, "capabilities"))
        speed = _finite_number(self.speed_kph, "speed_kph")
        if not 0 < speed <= 300:
            raise ValueError("speed_kph must be greater than 0 and no more than 300")
        object.__setattr__(self, "speed_kph", speed)
        prep = _finite_number(self.prep_time_minutes, "prep_time_minutes")
        if not 0 <= prep <= 1440:
            raise ValueError("prep_time_minutes must be between 0 and 1440")
        object.__setattr__(self, "prep_time_minutes", prep)
        try:
            status = self.status if isinstance(self.status, UnitStatus) else UnitStatus(self.status)
        except (TypeError, ValueError) as exc:
            raise ValueError("status must be available, busy, or offline") from exc
        object.__setattr__(self, "status", status)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ResponseUnit:
        if not isinstance(data, dict):
            raise ValueError("each response unit must be a JSON object")
        try:
            return cls(
                unit_id=data["unit_id"],
                latitude=data["latitude"],
                longitude=data["longitude"],
                capabilities=data["capabilities"],
                speed_kph=data.get("speed_kph", 40),
                prep_time_minutes=data.get("prep_time_minutes", 0),
                status=data.get("status", UnitStatus.AVAILABLE.value),
            )
        except KeyError as exc:
            raise ValueError(f"response unit is missing required field: {exc.args[0]}") from exc
