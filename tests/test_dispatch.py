from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eden.dispatch import haversine_km, plan_dispatch
from eden.io import MAX_SCENARIO_BYTES, load_scenario, scenario_from_dict
from eden.models import Incident, Priority, ResponseUnit, UnitStatus

ROOT = Path(__file__).resolve().parents[1]


class ModelValidationTests(unittest.TestCase):
    def test_incident_normalizes_priority_and_capabilities(self) -> None:
        incident = Incident(
            " I-1 ", 26.8, 80.9, "P1", [" Ambulance ", "ALS"],
            "2026-12-23T07:00:00+05:30",
        )
        self.assertEqual(incident.incident_id, "I-1")
        self.assertIs(incident.priority, Priority.P1)
        self.assertEqual(incident.required_capabilities, ("als", "ambulance"))

    def test_rejects_invalid_coordinates(self) -> None:
        with self.assertRaisesRegex(ValueError, "latitude"):
            Incident("I-1", 91, 0, Priority.P1, [])

    def test_rejects_non_finite_speed(self) -> None:
        with self.assertRaisesRegex(ValueError, "finite"):
            ResponseUnit("U-1", 0, 0, ["medical"], speed_kph=float("nan"))

    def test_rejects_naive_timestamp(self) -> None:
        with self.assertRaisesRegex(ValueError, "UTC offset"):
            Incident("I-1", 0, 0, Priority.P1, [], "2026-12-23T07:00:00")

    def test_rejects_duplicate_capabilities(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate capability"):
            ResponseUnit("U-1", 0, 0, ["medical", "Medical"])

    def test_rejects_unknown_unit_status(self) -> None:
        with self.assertRaisesRegex(ValueError, "status"):
            ResponseUnit("U-1", 0, 0, [], status="in-service")


class DispatchTests(unittest.TestCase):
    def test_haversine_rejects_invalid_coordinates(self) -> None:
        with self.assertRaisesRegex(ValueError, "latitude_a"):
            haversine_km(float("nan"), 0, 0, 0)

    def test_haversine_one_degree_at_equator(self) -> None:
        distance = haversine_km(0, 0, 0, 1)
        self.assertAlmostEqual(distance, 111.195, places=2)

    def test_selects_lowest_total_eta_not_only_distance(self) -> None:
        incident = Incident("I-1", 0, 0, Priority.P1, ["medical"])
        units = [
            ResponseUnit("NEAR-SLOW", 0, 0.1, ["medical"], 10, 0),
            ResponseUnit("FAR-FAST", 0, 0.2, ["medical"], 100, 0),
        ]
        plan = plan_dispatch([incident], units)
        self.assertEqual(plan.assignments[0].unit_id, "FAR-FAST")

    def test_capability_and_availability_are_required(self) -> None:
        incident = Incident("I-1", 0, 0, Priority.P1, ["medical", "als"])
        units = [
            ResponseUnit("BUSY", 0, 0, ["medical", "als"], status=UnitStatus.BUSY),
            ResponseUnit("BASIC", 0, 0, ["medical"]),
        ]
        plan = plan_dispatch([incident], units)
        self.assertEqual(plan.unassigned_incident_ids, ("I-1",))

    def test_priority_precedes_lower_priority_incident(self) -> None:
        critical = Incident("P1", 0, 0, Priority.P1, ["medical"], "2026-12-23T08:00:00+00:00")
        routine = Incident("P4", 0, 0, Priority.P4, ["medical"], "2026-12-23T07:00:00+00:00")
        unit = ResponseUnit("AMB-1", 0, 0, ["medical"])
        plan = plan_dispatch([routine, critical], [unit])
        self.assertEqual([item.incident_id for item in plan.assignments], ["P1"])
        self.assertEqual(plan.unassigned_incident_ids, ("P4",))

    def test_each_unit_is_assigned_at_most_once(self) -> None:
        incidents = [
            Incident("I-1", 0, 0, Priority.P1, ["medical"]),
            Incident("I-2", 0, 0, Priority.P2, ["medical"]),
        ]
        units = [ResponseUnit("U-1", 0, 0, ["medical"])]
        plan = plan_dispatch(incidents, units)
        self.assertEqual(len(plan.assignments), 1)
        self.assertEqual(plan.unassigned_incident_ids, ("I-2",))

    def test_ties_are_deterministic_by_unit_id(self) -> None:
        incident = Incident("I-1", 0, 0, Priority.P1, ["medical"])
        units = [
            ResponseUnit("UNIT-B", 0, 0, ["medical"]),
            ResponseUnit("UNIT-A", 0, 0, ["medical"]),
        ]
        self.assertEqual(plan_dispatch([incident], units).assignments[0].unit_id, "UNIT-A")

    def test_duplicate_ids_are_rejected(self) -> None:
        incidents = [
            Incident("DUP", 0, 0, Priority.P1, []),
            Incident("DUP", 1, 1, Priority.P2, []),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate incident_id"):
            plan_dispatch(incidents, [])

    def test_empty_inputs_produce_empty_plan(self) -> None:
        self.assertEqual(
            plan_dispatch([], []).to_dict()["summary"],
            {"assigned": 0, "unassigned": 0},
        )


class ScenarioAndCliTests(unittest.TestCase):
    def test_demo_scenario_loads(self) -> None:
        incidents, units = load_scenario(ROOT / "eden" / "data" / "demo_scenario.json")
        self.assertEqual(len(incidents), 4)
        self.assertEqual(len(units), 4)

    def test_scenario_rejects_file_larger_than_limit(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario = Path(directory) / "large.json"
            scenario.write_text(" " * (MAX_SCENARIO_BYTES + 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exceeds"):
                load_scenario(scenario)

    def test_scenario_rejects_missing_collections(self) -> None:
        with self.assertRaisesRegex(ValueError, "incidents"):
            scenario_from_dict({"units": []})

    def test_cli_demo_outputs_assignments_and_unassigned(self) -> None:
        completed = subprocess.run(
            [sys.executable, "-m", "eden", "demo"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["summary"], {"assigned": 3, "unassigned": 1})

    def test_cli_rejects_invalid_scenario(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario = Path(directory) / "invalid.json"
            scenario.write_text("{not-json", encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "-m", "eden", "plan", "--input", str(scenario)],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(completed.returncode, 2)
        self.assertIn("cannot read valid UTF-8 JSON scenario", completed.stderr)


if __name__ == "__main__":
    unittest.main()
