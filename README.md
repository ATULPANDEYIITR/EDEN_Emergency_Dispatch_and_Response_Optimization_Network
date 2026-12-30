# EDEN: Emergency Dispatch and Response Optimization Network

EDEN is a local, dependency-free reference implementation for planning emergency-response unit assignments. It demonstrates priority-aware incident ordering, capability matching, availability checks, geographic distance calculation, and estimated arrival-time ranking. It includes a Python CLI, a small C++17 reference executable, repeatable tests, and a container image definition.

> **Operational safety notice:** EDEN is a planning prototype, not a certified Computer-Aided Dispatch (CAD) system. Its estimates use straight-line distance and user-supplied average speeds. It does not account for live traffic, road networks, dispatch protocols, clinical triage, jurisdictional rules, radio communications, or live unit telemetry. Do not use it to make or automate real emergency-response decisions. A qualified authority must validate any operational adaptation, integrations, and procedures.

## Features

- P1–P4 incident prioritization, with oldest incident first within the same priority.
- Eligibility filtering by unit availability and required capabilities.
- Static scenario preflight diagnostics report per-incident eligible-unit counts, uncovered capabilities, and unit-status totals without allocating units.
- Haversine great-circle distance and ETA including configurable unit preparation time.
- Deterministic tie-breaking: lexicographically older incident subsets, then stable unit ordering.
- One assignment per available unit per planning run; unavailable and unqualified units are never selected.
- Priority-tiered minimum-cost matching maximizes coverage within a tier before minimizing aggregate ETA, avoiding avoidable unassigned incidents.
- Strict JSON loading: bounded byte reads, duplicate-key rejection, finite-number enforcement, UTF-8 validation, and unknown-field detection.
- Record-indexed validation errors to help identify invalid incidents and units.
- JSON scenario input, structured JSON output, and explicit unassigned-incident reporting.
- Python 3.10+ implementation with no runtime third-party dependencies.
- C++17 reference implementation built and tested with CMake/CTest.
- CLI version reporting with `python -m eden --version`.

## Requirements

- Python 3.10 or newer for the primary application.
- CMake 3.20 or newer and a C++17 compiler for the C++ reference target.
- Docker is optional and only required for the container workflow.

## Quick start

From the repository root:

```bash
python -m eden demo
```

The command loads the bundled scenario and prints a JSON dispatch plan. The top-level `main.py` remains available as a compatibility entry point:

```bash
python main.py demo
```

Plan from a custom scenario:

```bash
python -m eden plan --input path/to/scenario.json
```

Check scenario structure and static per-incident eligibility before planning:

```bash
python -m eden validate --input path/to/scenario.json
```

The validation report shows which available units independently satisfy each incident's full capability set. It does not reserve units or model simultaneous demand, routes, travel time, or dispatch policy; use `plan` to calculate assignments.

Show the installed package version:

```bash
python -m eden --version
```

Install the CLI locally:

```bash
python -m pip install .
eden demo
```

## Scenario format

The JSON document contains exactly two top-level keys: `incidents` and `units`. Unknown fields are rejected so misspellings do not silently change a dispatch plan. Coordinates are decimal latitude/longitude. Timestamps must be ISO-8601 and include a UTC offset. Capability names are case-insensitive and normalized to lowercase. Duplicate JSON object keys and non-standard `NaN`/`Infinity` constants are rejected.

```json
{
  "incidents": [
    {
      "incident_id": "INC-1",
      "latitude": 26.8467,
      "longitude": 80.9462,
      "priority": "P1",
      "required_capabilities": ["ambulance", "advanced_life_support"],
      "created_at": "2026-12-23T07:10:00+05:30",
      "description": "Critical medical response"
    }
  ],
  "units": [
    {
      "unit_id": "AMB-1",
      "latitude": 26.8480,
      "longitude": 80.9450,
      "capabilities": ["ambulance", "advanced_life_support"],
      "speed_kph": 42,
      "prep_time_minutes": 2,
      "status": "available"
    }
  ]
}
```

Incident fields: `incident_id`, `latitude`, `longitude`, `priority`, `required_capabilities`; `created_at` and `description` are optional. Priority must be `P1`, `P2`, `P3`, or `P4`.

Unit fields: `unit_id`, `latitude`, `longitude`, `capabilities`; `speed_kph`, `prep_time_minutes`, and `status` are optional. Status must be `available`, `busy`, or `offline`. Speed must be greater than zero and no more than 300 km/h. Preparation time must be between 0 and 1,440 minutes. A scenario file is limited to 1 MB.

The machine-readable [JSON Schema](schemas/scenario.schema.json) supports editor and scenario-generator validation. The Python loader remains authoritative for strict decoding, record-level checks, and application-specific behavior.

## Dispatch rules

1. Validate identifiers, coordinates, timestamps, capabilities, unit status, speed, and preparation time.
2. Process priority tiers in order: P1, P2, P3, then P4. Units assigned to a higher tier cannot be reused by a lower tier.
3. Within each tier, construct eligible incident-to-unit pairs. A pair exists only when the unit is available and has every required capability.
4. Solve a minimum-cost maximum matching for the tier. The solver first maximizes the number of incidents assigned, then minimizes combined ETA to the nearest microsecond.
5. For equal-cost solutions, prefer the lexicographically oldest incident subset, then use stable unit ordering for repeatable results.
6. Report incidents with no eligible unit as unassigned.

The solver uses a successive-shortest-augmenting-path min-cost flow algorithm. See [ALGORITHM.md](ALGORITHM.md) for the objective hierarchy, tie-cost construction, complexity and tested guarantees. It is optimal for the stated per-tier assignment objective, not a global multi-period vehicle-routing problem. Each planning run is limited to 500 incidents in any one priority tier and 50,000 eligible incident/unit pairs per tier to bound resource use. ETA remains a straight-line estimate and does not model road travel or dynamic events.

## Tests and quality checks

Run Python tests and bytecode compilation:

```bash
python -m compileall -q eden main.py tests
python -m unittest discover -s tests -v
```

The Python test suite contains 51 unit and CLI integration tests, including matching coverage, aggregate ETA, lexicographic tie-breaking, workload guards, exhaustive-reference checks, scenario-preflight diagnostics, and JSON Schema contract checks.

Build and test the C++ reference executable:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

The GitHub Actions workflow runs Python tests on Python 3.10–3.13, Ruff linting, and a C++17 CMake/CTest build on pushes and pull requests to `main`.

## Configuration

The only runtime setting is optional `EDEN_LOG_LEVEL`. Supported values are `CRITICAL`, `ERROR`, `WARNING`, `INFO`, and `DEBUG`; the default is `WARNING`. Copy `.env.example` as a reference, then export the variable in the shell or container environment. EDEN does not automatically load `.env` files and does not require secrets or external credentials.

PowerShell:

```powershell
$env:EDEN_LOG_LEVEL = "INFO"
python -m eden demo
```

Bash:

```bash
export EDEN_LOG_LEVEL=INFO
python -m eden demo
```

## Architecture

- `eden/models.py`: immutable, validated incident and response-unit domain models.
- `eden/dispatch.py`: distance/ETA calculations, eligibility filtering, and priority-tiered minimum-cost matching.
- `eden/diagnostics.py`: static per-incident eligibility checks and scenario summary reporting.
- `schemas/scenario.schema.json`: public JSON Schema for scenario editors and input-generation tools.
- `eden/io.py`: bounded JSON reads, strict JSON decoding, schema validation, and record-indexed error reporting.
- `eden/cli.py`: `demo`, `plan`, and `validate` commands, package version, logging configuration, and JSON output.
- `eden/data/demo_scenario.json`: packaged demonstration data.
- `main.cpp`: independent C++17 reference example and self-test entry point.
- `tests/`: Python unit and CLI integration tests.
- `.github/workflows/ci.yml`: Python lint/test matrix and C++ build/test job.

## Container build and run

Build and run the bundled demonstration:

```bash
docker build -t eden-dispatch:local .
docker run --rm eden-dispatch:local demo
```

Run a custom scenario by mounting its containing directory read-only:

```bash
docker run --rm -v "${PWD}/scenarios:/scenarios:ro" eden-dispatch:local plan --input /scenarios/scenario.json
```

The image runs as an unprivileged user. It is a CLI container, not a hosted service, so this repository does not claim a live URL or production deployment. The C++ target remains a compact single-incident selector reference; the Python CLI contains the full batch optimizer.

## Troubleshooting

- **`No module named eden`:** run commands from the repository root or install the project with `python -m pip install .`.
- **Unknown field error:** compare the JSON key with the documented incident and unit schemas. Unknown keys are rejected intentionally.
- **Duplicate JSON key or non-finite number:** remove duplicate object keys and use finite JSON numbers; `NaN` and `Infinity` are not valid scenario values.
- **Scenario validation error:** inspect the record index reported in the error, then check required fields, coordinate ranges, unique identifiers, capabilities, allowed status values, and timezone-aware timestamps.
- **Incident appears in `unassigned_incident_ids`:** no available unit had every required capability. Review the scenario data; EDEN does not relax eligibility rules.
- **CMake cannot find a compiler:** install a C++17-compatible compiler and CMake 3.20+; the Python application does not require C++.
- **Invalid log level:** set `EDEN_LOG_LEVEL` to one of the five documented values.

## Scope and next steps for operational adoption

An operational deployment would require, at minimum, authenticated and audited data ingestion, role-based access, encrypted transport and storage, validated road-network routing, live traffic and unit-status feeds, jurisdictional dispatch policy, failover and observability, privacy review, human authorization, field exercises, and independent safety/security assessment. Those integrations are intentionally absent rather than simulated as live capabilities.
