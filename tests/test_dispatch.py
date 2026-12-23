from __future__ import annotations

import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eden.dispatch import (
    ETA_PRECISION_MICROSECONDS,
    _minimum_cost_maximum_matching,
    haversine_km,
    plan_dispatch,
)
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

    def test_rejects_integer_too_large_for_finite_float(self) -> None:
        with self.assertRaisesRegex(ValueError, "finite"):
            Incident("I-1", 10**1000, 0, Priority.P1, [])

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

    def test_haversine_rejects_integer_outside_float_range(self) -> None:
        with self.assertRaisesRegex(ValueError, "latitude_a must be finite"):
            haversine_km(10**1000, 0, 0, 0)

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
            ResponseUnit("OFFLINE", 0, 0, ["medical", "als"], status=UnitStatus.OFFLINE),
            ResponseUnit("BASIC", 0, 0, ["medical"]),
        ]
        plan = plan_dispatch([incident], units)
        self.assertEqual(plan.unassigned_incident_ids, ("I-1",))

    def test_optimizer_maximizes_coverage_before_eta(self) -> None:
        flexible = Incident(
            "FLEX", 0, 0, Priority.P1, ["medical"], "2026-12-23T07:00:00+00:00"
        )
        specialist = Incident(
            "ALS", 0, 0, Priority.P1, ["medical", "als"], "2026-12-23T07:01:00+00:00"
        )
        units = [
            ResponseUnit("AMB-ALS", 0, 0, ["medical", "als"]),
            ResponseUnit("AMB-BASIC", 0, 0, ["medical"]),
        ]
        plan = plan_dispatch([flexible, specialist], units)
        self.assertEqual(
            {item.incident_id: item.unit_id for item in plan.assignments},
            {"FLEX": "AMB-BASIC", "ALS": "AMB-ALS"},
        )
        self.assertEqual(plan.unassigned_incident_ids, ())

    def test_optimizer_minimizes_total_eta_across_the_priority_tier(self) -> None:
        first = Incident("INC-A", -4, 1, Priority.P1, ["response"], "2026-12-23T07:00:00+00:00")
        second = Incident("INC-B", 4, 1, Priority.P1, ["response"], "2026-12-23T07:01:00+00:00")
        units = [
            ResponseUnit("UNIT-A", -4, 5, ["response"], speed_kph=10),
            ResponseUnit("UNIT-B", -2, -4, ["response"], speed_kph=50, prep_time_minutes=5),
        ]
        plan = plan_dispatch([first, second], units)
        self.assertEqual(
            {item.incident_id: item.unit_id for item in plan.assignments},
            {"INC-A": "UNIT-A", "INC-B": "UNIT-B"},
        )
        self.assertEqual(len(plan.assignments), 2)

    def test_equal_cost_tie_prefers_older_incident(self) -> None:
        older = Incident("OLDER", 0, 0, Priority.P2, ["medical"], "2026-12-23T07:00:00+00:00")
        newer = Incident("NEWER", 0, 0, Priority.P2, ["medical"], "2026-12-23T07:01:00+00:00")
        plan = plan_dispatch(
            [newer, older],
            [ResponseUnit("UNIT-1", 0, 0, ["medical"])],
        )
        self.assertEqual([item.incident_id for item in plan.assignments], ["OLDER"])
        self.assertEqual(plan.unassigned_incident_ids, ("NEWER",))

    def test_equal_cost_matching_prefers_lexicographically_oldest_incidents(self) -> None:
        candidates = [
            [(0, 0.0, 1.0, 1.0), (1, 0.0, 1.0, 1.0)]
            for _ in range(4)
        ]
        selected = _minimum_cost_maximum_matching(candidates, 2)
        self.assertEqual(set(selected), {0, 1})

    def test_matching_solver_matches_exhaustive_small_graphs(self) -> None:
        rng = random.Random(20261223)
        cases = ((1, 1), (2, 3), (3, 2), (3, 3), (4, 3))
        for incident_count, unit_count in cases:
            for _ in range(12):
                candidates = []
                costs: list[dict[int, int]] = []
                for _incident_index in range(incident_count):
                    row = []
                    row_costs: dict[int, int] = {}
                    for unit_index in range(unit_count):
                        if rng.random() < 0.65:
                            cost = rng.randint(1, 250)
                            eta = cost / ETA_PRECISION_MICROSECONDS
                            row.append((unit_index, 0.0, eta, eta))
                            row_costs[unit_index] = cost
                    candidates.append(row)
                    costs.append(row_costs)

                best_cardinality = -1
                best_cost: int | None = None

                def enumerate_matchings(
                    incident_index: int,
                    used_units: set[int],
                    total_cost: int,
                    count: int,
                    tier_size: int = incident_count,
                    candidate_costs: list[dict[int, int]] = costs,
                ) -> None:
                    nonlocal best_cardinality, best_cost
                    if incident_index == tier_size:
                        if count > best_cardinality or (
                            count == best_cardinality
                            and (best_cost is None or total_cost < best_cost)
                        ):
                            best_cardinality = count
                            best_cost = total_cost
                        return

                    enumerate_matchings(incident_index + 1, used_units, total_cost, count)
                    for unit_index, cost in candidate_costs[incident_index].items():
                        if unit_index in used_units:
                            continue
                        used_units.add(unit_index)
                        enumerate_matchings(
                            incident_index + 1,
                            used_units,
                            total_cost + cost,
                            count + 1,
                        )
                        used_units.remove(unit_index)

                enumerate_matchings(0, set(), 0, 0)
                selected = _minimum_cost_maximum_matching(candidates, unit_count)
                selected_cost = sum(
                    round(details[3] * ETA_PRECISION_MICROSECONDS)
                    for details in selected.values()
                )
                self.assertEqual(
                    (len(selected), selected_cost),
                    (best_cardinality, best_cost),
                    msg=(
                        f"Mismatch for graph with {incident_count} incidents and "
                        f"{unit_count} units: {candidates}"
                    ),
                )

    def test_rejects_non_finite_estimated_eta(self) -> None:
        incident = Incident("INC-1", 0, 0, Priority.P1, ["medical"])
        unit = ResponseUnit("UNIT-1", 0, 1, ["medical"], speed_kph=5e-324)
        with self.assertRaisesRegex(ValueError, "response time is not finite"):
            plan_dispatch([incident], [unit])

    def test_candidate_edge_limit_fails_safely(self) -> None:
        incident = Incident("INC-1", 0, 0, Priority.P1, ["medical"])
        units = [
            ResponseUnit("UNIT-1", 0, 0, ["medical"]),
            ResponseUnit("UNIT-2", 0, 1, ["medical"]),
        ]
        with patch("eden.dispatch.MAX_MATCHING_EDGES", 1):
            with self.assertRaisesRegex(ValueError, "eligible-pair limit"):
                plan_dispatch([incident], units)

    def test_priority_tier_size_limit_fails_safely(self) -> None:
        incidents = [
            Incident("INC-1", 0, 0, Priority.P1, []),
            Incident("INC-2", 0, 0, Priority.P1, []),
        ]
        with patch("eden.dispatch.MAX_PRIORITY_TIER_INCIDENTS", 1):
            with self.assertRaisesRegex(ValueError, "priority tier contains"):
                plan_dispatch(incidents, [])

    def test_priority_precedes_lower_priority_incident(self) -> None:
        critical = Incident("P1", 0, 0, Priority.P1, ["medical"], "2026-12-23T08:00:00+00:00")
        routine = Incident("P4", 0, 0, Priority.P4, ["medical"], "2026-12-23T07:00:00+00:00")
        unit = ResponseUnit("AMB-1", 0, 0, ["medical"])
        plan = plan_dispatch([routine, critical], [unit])
        self.assertEqual([item.incident_id for item in plan.assignments], ["P1"])
        self.assertEqual(plan.unassigned_incident_ids, ("P4",))

    def test_timezone_offsets_are_compared_as_instants(self) -> None:
        earlier = Incident("EARLIER", 0, 0, Priority.P1, ["medical"], "2026-12-23T08:00:00+01:00")
        later = Incident("LATER", 0, 0, Priority.P1, ["medical"], "2026-12-23T07:30:00+00:00")
        plan = plan_dispatch([later, earlier], [ResponseUnit("U-1", 0, 0, ["medical"])])
        self.assertEqual(plan.assignments[0].incident_id, "EARLIER")
        self.assertEqual(plan.unassigned_incident_ids, ("LATER",))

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

    def test_duplicate_incident_ids_are_rejected(self) -> None:
        incidents = [
            Incident("DUP", 0, 0, Priority.P1, []),
            Incident("DUP", 1, 1, Priority.P2, []),
        ]
        with self.assertRaisesRegex(ValueError, "duplicate incident_id"):
            plan_dispatch(incidents, [])

    def test_duplicate_unit_ids_are_rejected(self) -> None:
        units = [ResponseUnit("DUP", 0, 0, []), ResponseUnit("DUP", 1, 1, [])]
        with self.assertRaisesRegex(ValueError, "duplicate unit_id"):
            plan_dispatch([], units)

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
            scenario.write_bytes(b" " * (MAX_SCENARIO_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "exceeds"):
                load_scenario(scenario)

    def test_scenario_rejects_missing_collections(self) -> None:
        with self.assertRaisesRegex(ValueError, "incidents"):
            scenario_from_dict({"units": []})

    def test_scenario_rejects_unknown_root_fields(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown field.*incident"):
            scenario_from_dict({"incidents": [], "units": [], "incident": []})

    def test_scenario_rejects_unknown_incident_fields_with_index(self) -> None:
        payload = {
            "incidents": [
                {
                    "incident_id": "I-1",
                    "latitude": 0,
                    "longitude": 0,
                    "priority": "P1",
                    "required_capabilities": [],
                    "requred_capabilities": [],
                }
            ],
            "units": [],
        }
        with self.assertRaisesRegex(ValueError, r"incidents\[0\].*requred_capabilities"):
            scenario_from_dict(payload)

    def test_scenario_rejects_duplicate_json_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario = Path(directory) / "duplicate.json"
            scenario.write_text('{"incidents": [], "incidents": [], "units": []}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON object key"):
                load_scenario(scenario)

    def test_scenario_rejects_non_standard_nan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario = Path(directory) / "nan.json"
            scenario.write_text(
                '{"incidents": [{"incident_id": "I-1", "latitude": NaN}], "units": []}',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "non-standard numeric constant"):
                load_scenario(scenario)

    def test_scenario_rejects_exponential_overflow(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario = Path(directory) / "overflow.json"
            scenario.write_text(
                '{"incidents": [{"incident_id": "I-1", "latitude": 1e999, '
                '"longitude": 0, "priority": "P1", "required_capabilities": []}], '
                '"units": []}',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "latitude must be finite"):
                load_scenario(scenario)

    def test_scenario_rejects_invalid_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            scenario = Path(directory) / "invalid-utf8.json"
            scenario.write_bytes(b"{\xff}")
            with self.assertRaisesRegex(ValueError, "not valid UTF-8"):
                load_scenario(scenario)

    def test_cli_reports_package_version(self) -> None:
        completed = subprocess.run(
            [sys.executable, "-m", "eden", "--version"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout.strip(), "eden 0.4.0")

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
