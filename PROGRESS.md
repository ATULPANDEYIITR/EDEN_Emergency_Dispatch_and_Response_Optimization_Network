# EDEN progress log

Updated: 2026-12-23

## Completed

- Verified GitHub admin and push access on `main`; preserved the original commit on `backup-before-agent`.
- Implemented strict, bounded JSON scenario loading, validated immutable domain models, a Python CLI and version reporting.
- Replaced the original greedy dispatch selection with priority-tiered minimum-cost maximum matching. Each priority tier maximises coverage first, then minimises combined ETA; deterministic ties favour older incidents and stable unit IDs.
- Added assignment workload guards: 500 incidents and 50,000 eligible pairs per priority tier.
- Kept non-finite ETA calculations from entering the solver; retained coordinate, status, capability, timestamp and speed validation.
- Updated the C++ single-incident reference selector to validate coordinate, speed and preparation-time limits.
- Expanded Python coverage to 37 tests, including cases where greedy allocation stranded a specialist incident, global ETA improvements, age tie-breaking, non-finite estimates and workload limits.
- Independently compared the min-cost matching routine with exhaustive search over hundreds of small random cost matrices; cardinality and minimum-cost objectives matched.
- Updated README, CHANGELOG, PLAN and package version to 0.3.0.

## Verification

- The 0.2.0 revision's C++ workflow passed, but its Python matrix failed Ruff on one 101-character line in `eden/dispatch.py`. The line-length issue was corrected in commit `dc15655e0e389cd3b1fca33e22f840eb6d72a37f`.
- The 0.3.0 code and 37-test suite are pushed; hosted CI for this optimizer refinement is pending.
- The local shell cannot resolve GitHub, and Ruff is not installed locally. The matching algorithm was tested independently against exhaustive search; integrated project tests will run in GitHub Actions.

## Decisions

- P1 is processed before P2, then P3 and P4. A unit assigned in a higher tier is not reused in a lower tier.
- Within a priority tier, maximize coverage before minimizing total ETA, with ETA comparison rounded to microseconds and deterministic tie-breaking.
- Each priority tier is limited to 500 incidents and 50,000 eligible pairs to bound solver resource use.
- Python is the batch optimizer; C++ remains a compact single-incident reference selector.
- No database, web API, maps provider, paid service, production integration or credential was introduced.

## Pending / limitations

- Verify the final optimizer commit on GitHub Actions across Python 3.10–3.13 and C++17.
- Road-network routing, live traffic, dispatch policies, live unit telemetry, identity/access controls, audit, privacy review, failover and field validation remain out of scope.
- Docker cannot be built in the local environment because the Docker CLI is unavailable.
- Backup/release tags are not available through the connected GitHub action set.
- EDEN is an advisory planning prototype, not a certified emergency dispatch system.
