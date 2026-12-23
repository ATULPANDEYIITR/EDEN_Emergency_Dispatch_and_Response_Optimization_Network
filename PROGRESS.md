# EDEN progress log

Updated: 2026-12-23

## Completed

- Verified GitHub admin and push access on `main`; preserved the original commit on `backup-before-agent`.
- Implemented a priority-aware, capability-constrained dispatch planner, Haversine ETA estimation, bounded scenario loading, and a Python CLI.
- Hardened scenario ingestion: read at most 1 MB plus one sentinel byte, reject duplicate object keys, reject non-standard numeric constants, validate UTF-8, reject unknown schema fields, and include record indices in input errors.
- Hardened numeric handling for values too large to convert to finite floating-point numbers, including direct distance-function input.
- Added `eden --version` / `python -m eden --version` output and updated package version to 0.2.0.
- Aligned C++ reference validation with Python coordinate, speed, and preparation-time limits; added invalid preparation-time self-test.
- Expanded the Python suite to 31 tests covering strict JSON, schema mistakes, finite-number edge cases, time-zone ordering, IDs, dispatch rules, and CLI behavior.
- Local verification passed: 31/31 Python tests, bytecode compilation, CLI version and demonstration smoke checks, C++17 warning-as-error build, and 1/1 CTest.
- Updated README, CHANGELOG, PLAN, and PROGRESS documentation.

## Decisions

- Python remains the primary application; C++ remains a compact reference implementation.
- The dispatcher remains a deterministic greedy advisory heuristic, not a globally optimal vehicle-routing solver.
- Scenario JSON is now a strict input contract: unknown fields and duplicate keys fail rather than being ignored.
- No network service, database, third-party runtime dependency, paid service, production integration, or credential was introduced.
- `backup-before-agent` remains a branch, not a tag, because tag creation is not exposed by the connected GitHub action set.

## Pending / limitations

- Verify this 0.2.0 refinement on GitHub Actions, including Ruff across Python 3.10–3.13 and the C++17 job.
- Ruff is not installed in the local execution environment; the required lint check is enforced by GitHub Actions.
- A fresh git clone could not be performed because direct GitHub network resolution is unavailable in the local shell. Source files were read from GitHub and exercised in a local validation workspace; GitHub Actions performs clean checkout verification.
- Docker remains unbuilt locally because the Docker CLI is unavailable.
- Backup/release tags remain unavailable through the connected GitHub action set.
- This is not certified for real emergency dispatch. Road routing, live traffic/telemetry, dispatch policies, human authorization, identity/access controls, audit, privacy review, failover, and field safety validation remain out of scope.
