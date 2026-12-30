"""Tests for static scenario eligibility diagnostics and the validate CLI command."""

from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from eden.cli import main
from eden.diagnostics import analyze_scenario
from eden.models import Incident, Priority, ResponseUnit, UnitStatus


def make_incident(
    incident_id: str,
    capabilities: tuple[str, ...],
    priority: Priority = Priority.P1,
) -> Incident:
    return Incident(
        incident_id=incident_id,
        latitude=26.8467,
        longitude=80.9462,
        priority=priority,
        required_capabilities=capabilities,
    )


def make_unit(
    unit_id: str,
    capabilities: tuple[str, ...],
    status: UnitStatus = UnitStatus.AVAILABLE,
) -> ResponseUnit:
    return ResponseUnit(
        unit_id=unit_id,
        latitude=26.8480,
        longitude=80.9450,
        capabilities=capabilities,
        status=status,
    )


class ScenarioDiagnosticsTests(unittest.TestCase):
    def test_reports_eligible_units_and_status_counts(self) -> None:
        incidents = [
            make_incident("INC-1", ("ambulance", "advanced_life_support")),
            make_incident("INC-2", ("fire",), Priority.P2),
            make_incident("INC-3", ("hazmat",), Priority.P3),
        ]
        units = [
            make_unit("AMB-1", ("ambulance", "advanced_life_support")),
            make_unit("AMB-2", ("ambulance", "advanced_life_support")),
            make_unit("FIRE-1", ("fire",), UnitStatus.BUSY),
            make_unit("RESCUE-1", ("rescue",), UnitStatus.OFFLINE),
        ]

        result = analyze_scenario(incidents, units).to_dict()

        self.assertEqual(result["summary"]["available_unit_count"], 2)
        self.assertEqual(result["summary"]["individually_eligible_incident_count"], 1)
        self.assertEqual(result["summary"]["incidents_without_eligible_unit_count"], 2)
        self.assertEqual(result["summary"]["static_eligibility_percent"], 33.33)
        self.assertEqual(result["priority_counts"], {"P1": 1, "P2": 1, "P3": 1, "P4": 0})
        self.assertEqual(result["unit_status_counts"], {"available": 2, "busy": 1, "offline": 1})
        self.assertEqual(result["incident_checks"][0]["eligible_unit_count"], 2)
        self.assertEqual(
            result["incident_checks"][1]["reason"],
            "no_single_unit_satisfies_all_required_capabilities",
        )

    def test_requires_one_unit_to_hold_the_complete_capability_set(self) -> None:
        incident = make_incident("INC-1", ("fire", "medical"))
        units = [
            make_unit("FIRE-1", ("fire",)),
            make_unit("MED-1", ("medical",)),
        ]

        check = analyze_scenario([incident], units).to_dict()["incident_checks"][0]

        self.assertFalse(check["eligible"])
        self.assertEqual(check["eligible_unit_count"], 0)
        self.assertEqual(check["uncovered_capabilities"], [])
        self.assertEqual(
            check["reason"],
            "no_single_unit_satisfies_all_required_capabilities",
        )

    def test_reports_missing_capabilities_deterministically(self) -> None:
        incident = make_incident("INC-1", ("fire", "medical", "rescue"))
        units = [make_unit("FIRE-1", ("fire",))]

        check = analyze_scenario([incident], units).to_dict()["incident_checks"][0]

        self.assertEqual(check["uncovered_capabilities"], ["medical", "rescue"])

    def test_reports_no_available_units(self) -> None:
        incident = make_incident("INC-1", ("ambulance",))
        units = [make_unit("AMB-1", ("ambulance",), UnitStatus.BUSY)]

        result = analyze_scenario([incident], units).to_dict()

        self.assertEqual(result["incident_checks"][0]["reason"], "no_available_units")
        self.assertEqual(result["warnings"][0], "No response units are marked available.")

    def test_empty_scenario_has_no_division_error(self) -> None:
        result = analyze_scenario([], []).to_dict()

        self.assertIsNone(result["summary"]["static_eligibility_percent"])
        self.assertEqual(result["summary"]["incident_count"], 0)
        self.assertEqual(result["warnings"], [])

    def test_rejects_wrong_types_and_duplicate_identifiers(self) -> None:
        with self.assertRaises(TypeError):
            analyze_scenario(["not an incident"], [])

        duplicate_incidents = [
            make_incident("INC-1", ()),
            make_incident("INC-1", ("fire",)),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate incident_id"):
            analyze_scenario(duplicate_incidents, [])

        duplicate_units = [
            make_unit("UNIT-1", ()),
            make_unit("UNIT-1", ("fire",)),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate unit_id"):
            analyze_scenario([], duplicate_units)

    def test_validate_cli_emits_machine_readable_diagnostics(self) -> None:
        payload = {
            "incidents": [
                {
                    "incident_id": "INC-1",
                    "latitude": 26.8467,
                    "longitude": 80.9462,
                    "priority": "P1",
                    "required_capabilities": ["ambulance"],
                }
            ],
            "units": [
                {
                    "unit_id": "AMB-1",
                    "latitude": 26.8480,
                    "longitude": 80.9450,
                    "capabilities": ["ambulance"],
                    "status": "available",
                }
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            scenario_path = Path(directory) / "scenario.json"
            scenario_path.write_text(json.dumps(payload), encoding="utf-8")
            output = StringIO()
            with redirect_stdout(output):
                exit_code = main(["validate", "--input", str(scenario_path)])

        self.assertEqual(exit_code, 0)
        result = json.loads(output.getvalue())
        self.assertTrue(result["schema_valid"])
        self.assertEqual(result["summary"]["individually_eligible_incident_count"], 1)


if __name__ == "__main__":
    unittest.main()
