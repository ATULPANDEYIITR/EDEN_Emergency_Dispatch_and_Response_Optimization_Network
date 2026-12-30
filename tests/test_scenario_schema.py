"""Keep the public JSON Schema aligned with EDEN's strict scenario loader."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from eden.io import INCIDENT_FIELDS, SCENARIO_FIELDS, UNIT_FIELDS
from eden.models import Priority, UnitStatus

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "scenario.schema.json"


class ScenarioSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with SCHEMA_PATH.open(encoding="utf-8") as schema_file:
            cls.schema = json.load(schema_file)

    def test_root_schema_matches_supported_scenario_fields(self) -> None:
        self.assertEqual(set(self.schema["properties"]), SCENARIO_FIELDS)
        self.assertEqual(set(self.schema["required"]), SCENARIO_FIELDS)
        self.assertFalse(self.schema["additionalProperties"])
        self.assertEqual(
            self.schema["properties"]["incidents"]["items"]["$ref"],
            "#/$defs/incident",
        )
        self.assertEqual(
            self.schema["properties"]["units"]["items"]["$ref"],
            "#/$defs/response_unit",
        )

    def test_incident_schema_matches_loader_fields(self) -> None:
        incident = self.schema["$defs"]["incident"]

        self.assertEqual(set(incident["properties"]), INCIDENT_FIELDS)
        self.assertEqual(
            set(incident["required"]),
            {
                "incident_id",
                "latitude",
                "longitude",
                "priority",
                "required_capabilities",
            },
        )
        self.assertFalse(incident["additionalProperties"])
        self.assertEqual(incident["properties"]["priority"]["enum"], [
            priority.value for priority in Priority
        ])

    def test_unit_schema_matches_loader_fields(self) -> None:
        unit = self.schema["$defs"]["response_unit"]

        self.assertEqual(set(unit["properties"]), UNIT_FIELDS)
        self.assertEqual(
            set(unit["required"]),
            {"unit_id", "latitude", "longitude", "capabilities"},
        )
        self.assertFalse(unit["additionalProperties"])
        self.assertEqual(
            unit["properties"]["status"]["enum"],
            [status.value for status in UnitStatus],
        )

    def test_numeric_ranges_match_domain_models(self) -> None:
        definitions = self.schema["$defs"]
        unit = definitions["response_unit"]["properties"]

        self.assertEqual(
            (definitions["latitude"]["minimum"], definitions["latitude"]["maximum"]),
            (-90, 90),
        )
        self.assertEqual(
            (definitions["longitude"]["minimum"], definitions["longitude"]["maximum"]),
            (-180, 180),
        )
        self.assertEqual(unit["speed_kph"]["exclusiveMinimum"], 0)
        self.assertEqual(unit["speed_kph"]["maximum"], 300)
        self.assertEqual(unit["prep_time_minutes"]["minimum"], 0)
        self.assertEqual(unit["prep_time_minutes"]["maximum"], 1440)

    def test_capability_and_timestamp_constraints_are_explicit(self) -> None:
        definitions = self.schema["$defs"]
        incident = definitions["incident"]["properties"]

        self.assertTrue(definitions["capability_set"]["uniqueItems"])
        self.assertEqual(
            definitions["capability_set"]["items"]["$ref"],
            "#/$defs/capability",
        )
        self.assertEqual(incident["created_at"]["format"], "date-time")


if __name__ == "__main__":
    unittest.main()
