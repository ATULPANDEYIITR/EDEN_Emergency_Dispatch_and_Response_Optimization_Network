# Changelog

All notable project changes are recorded here.

## [0.5.0] - 2026-12-30

### Added
- Static scenario preflight diagnostics with per-incident eligibility counts, uncovered capability reporting, and unit-status summaries.
- CLI `validate --input` command for machine-readable checks before assignment planning.
- Unit and CLI integration coverage for capability combinations, unavailable units, duplicate identifiers, empty scenarios, diagnostic output, and JSON Schema contract synchronization.
- Draft 2020-12 JSON Schema for incident and response-unit scenario definitions.

## [0.4.0] - 2026-12-23

### Added
- Lexicographic older-incident preference for equal-cost matching solutions.
- Deterministic exhaustive-reference tests comparing solver cardinality and minimum ETA against feasible matchings on small generated graphs.
- Algorithm documentation for objective ordering, tie costs, workload bounds and complexity.

### Changed
- Strengthened assignment tie costs so incident-age preference is not reduced to an aggregate rank sum.

## [0.3.0] - 2026-12-23

### Added
- Priority-tiered minimum-cost maximum matching for batch incident assignment.
- Maximum coverage before aggregate ETA minimization within each priority tier.
- Deterministic age/unit tie-breaking and resource limits for assignment graph size.
- Regression coverage for greedy-stranding cases, global ETA, tie-breaking, non-finite ETA, and workload guards.

### Changed
- Replaced sequential greedy unit selection with a successive-shortest-augmenting-path min-cost flow solver.
- Clarified that the C++ target is a single-incident reference selector while Python provides the batch optimizer.

## [0.2.0] - 2026-12-23

### Added
- Bounded scenario reads that do not rely on a pre-read file-size check.
- Strict JSON decoding that rejects duplicate object keys, non-standard numeric constants, invalid UTF-8, and excessive nesting.
- Explicit allowed-field validation with incident/unit record indices in validation errors.
- Safe handling for integers too large to convert to finite floating-point values.
- CLI `--version` reporting.
- Additional regression tests for malformed and ambiguous inputs, time-zone ordering, and identifier uniqueness.
- C++ reference validation for incident/unit coordinates and unit speed/preparation limits.

### Changed
- Increased Python unit and CLI integration coverage from 20 to 31 tests.
- Aligned C++ preparation-time validation with the Python domain model.

## [0.1.0] - 2026-12-23

### Added
- Priority-aware, capability-constrained dispatch planning in Python.
- Coordinate, timestamp, identifier, unit-status, speed, and preparation-time validation.
- Haversine distance and ETA calculation with deterministic unit selection.
- JSON scenario loading, CLI commands, and a packaged demonstration scenario.
- C++17 reference dispatch executable with self-tests.
- Python unit/CLI tests, CTest coverage, GitHub Actions CI, and Dependabot configuration.
- Dockerfile, security guidance, and project operations documentation.

### Changed
- Replaced placeholder Python and C++ launchers with functioning dispatch-planning examples.
- Expanded README, build settings, and ignore rules.
