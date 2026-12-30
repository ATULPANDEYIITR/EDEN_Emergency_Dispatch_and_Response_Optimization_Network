# EDEN progress log

Updated: 2026-12-30

## Completed

- Preserved the original starter commit on `backup-before-agent`.
- Built strict bounded scenario ingestion, validated immutable domain models and the Python planning CLI.
- Implemented priority-tiered minimum-cost maximum matching with maximum coverage before aggregate ETA minimisation.
- Strengthened equal-cost matching behavior: the selected incident subset now uses a lexicographic age preference rather than only an aggregate rank sum; stable unit ordering preserves reproducibility.
- Added limits of 500 incidents and 50,000 eligible incident/unit pairs per priority tier.
- Added brute-force reference tests. Deterministic small graphs are exhaustively enumerated and the production solver is checked for maximum cardinality and minimum total ETA.
- Added static scenario preflight diagnostics, including per-incident eligible-unit counts, uncovered capabilities, availability totals, and clear reasons when no single available unit satisfies an incident.
- Added the `eden validate --input` command and seven diagnostics/CLI integration tests.
- Published a Draft 2020-12 JSON Schema for scenario editors and generators, with five contract tests for field synchronization, required fields, enumerations, numeric ranges, capabilities, and timestamp formatting.
- Expanded the Python test suite to 51 unit and CLI tests.
- Added algorithm documentation covering the objective hierarchy, tie costs, complexity and scope boundaries.
- Retained numeric, JSON, coordinate, capability, availability and timestamp validation.
- Updated package and CMake project version, README, CHANGELOG and implementation plan to 0.5.0.

## Verification

- Version 0.4.0 passed GitHub Actions run 51233429572: Python 3.10, 3.11, 3.12, 3.13, Ruff, bytecode compilation, unit/CLI tests, and C++17 CMake/CTest.
- Version 0.5.0 passed GitHub Actions run 52675412733: Python 3.10, 3.11, 3.12 and 3.13, Ruff, bytecode compilation, 51 unit/CLI/schema tests, and C++17 CMake/CTest (all five jobs successful).
- The exhaustive-reference regression test is part of the repository suite and will run in all four Python CI jobs.
- Docker remains unbuilt locally because the Docker CLI is unavailable.

## Decisions

- P1 is processed before P2, then P3 and P4. A unit assigned to a higher tier is not reused in a lower tier.
- Within each priority tier, the solver maximises coverage, then minimises total ETA rounded to microseconds. Equal-cost incident subsets prefer older incidents lexicographically.
- Workload is bounded to 500 incidents and 50,000 eligible pairs in each priority tier.
- Python is the batch optimiser; C++ remains a compact single-incident reference selector.
- No database, web API, maps provider, paid service, production integration or credential was introduced.

## Pending / limitations

- Verify 0.5.0 on GitHub Actions across Python 3.10–3.13 and C++17.
- Road-network routing, live traffic, live unit telemetry, local dispatch rules, identity/access controls, audit, privacy review, resilience and field validation remain out of scope.
- EDEN remains an advisory planning prototype, not a certified emergency dispatch system.
