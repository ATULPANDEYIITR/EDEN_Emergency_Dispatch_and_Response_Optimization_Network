# EDEN progress log

Updated: 2026-12-23

## Completed

- Verified the linked GitHub account has admin and push permissions on `main`.
- Confirmed the repository initially contained only a placeholder Python script, a placeholder C++ executable, a minimal CMake file, a one-line README, and ignore rules.
- Preserved the original commit `d3f84884cca76c0ce37f55451cb8e70a3c42a180` on branch `backup-before-agent`.
- Implemented validated Python incident/unit models, a priority-aware capability-constrained dispatch planner, Haversine distance and ETA calculation, bounded JSON scenario loading, and CLI commands.
- Replaced the C++ placeholder with a C++17 reference selection example and executable self-test.
- Added 20 Python unit/CLI tests, CTest coverage, GitHub Actions CI, Dependabot, Docker packaging, `.env.example`, `PLAN.md`, `CHANGELOG.md`, security guidance, and operational documentation.
- Local verification passed: Python bytecode compilation; 20/20 Python tests; CMake configure/build; 1/1 CTest. Sample output assigned three incidents and left the unsupported hazmat request unassigned.
- Built the Python wheel with the locally installed build backend, installed it into an isolated target directory, and verified the installed CLI can load its bundled demo data.
- The verified GitHub Actions run `51227611388` on commit `a1e512ddced167fb72719040a94d0c532051a328` passed all five jobs: Python 3.10, 3.11, 3.12, 3.13 and C++17 build/tests.
- Updated CI actions to v7 after the hosted runner warned about Node 20 deprecation and Dependabot supplied v7 updates.

## Decisions

- Python standard library only at runtime; no database, network service, maps provider, API credentials, or paid dependency was introduced.
- P1 is most urgent; equal-priority incidents sort by creation time and ID. Eligible units are ranked by estimated travel plus preparation time, with deterministic ID tie-breaks.
- `backup-before-agent` is a branch because the connected GitHub actions expose no tag-creation method. It is not represented as a tag.
- A CLI/container deployment is prepared; no hosted service is configured, so there is no live URL.
- An attempted CI extension for automated package installation and Docker build/run exited before scheduling any jobs. That unverified extension was removed, restoring the previously successful Python/C++ workflow. The Python package installation path was verified locally; Docker was not.

## Pending / limitations

- Re-run CI against the final restoration commit to confirm the default branch is green.
- A manual fresh clone and full README-only run were not performed through this connector. GitHub-hosted Actions did perform a clean checkout and passed the Python/C++ checks.
- Create backup and release tags if a Git interface with tag creation becomes available.
- Docker could not be built locally because the Docker CLI is unavailable in this execution environment.
- The standard isolated `pip install .` attempt could not download its build backend because package-network access is disabled; a local-backend wheel build and installed-package smoke test passed.
- This prototype is not safe or certified for real emergency dispatch. Live roads/traffic, unit telemetry, dispatch rules, human authorization, authentication, audit trails, privacy/security review, failover, and field validation remain outside scope.
