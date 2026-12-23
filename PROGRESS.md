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
- Built the Python wheel with the locally installed build backend and verified the installed CLI can load its bundled demo data.
- First remote CI run found Ruff import-order and deprecated-import findings; those code issues were corrected. The C++ build/test job passed on that run.
- Updated GitHub Actions references to v7 after Dependabot exposed the newer action releases and the hosted runner warned about Node 20 deprecation.

## Decisions

- Python standard library only at runtime; no database, network service, maps provider, API credentials, or paid dependency was introduced.
- P1 is most urgent; equal-priority incidents sort by creation time and ID. Eligible units are ranked by estimated travel plus preparation time, with deterministic ID tie-breaks.
- `backup-before-agent` is a branch because the connected GitHub actions expose no tag-creation method. It is not represented as a tag.
- A CLI/container deployment is prepared; no hosted service is configured, so there is no live URL.

## Pending / limitations

- Verify the GitHub Actions run on the final pushed default-branch commit.
- A fresh remote clone cannot be performed through the connected GitHub actions; CI performs a fresh GitHub-hosted checkout, while local tests run from the clean authored workspace.
- Create a `backup-before-agent` tag and release tag if a Git interface with tag creation becomes available.
- Docker could not be built locally because the Docker CLI is unavailable in this execution environment.
- The standard isolated package-install attempt could not download its build backend because package-network access is disabled; a local-backend wheel build and installed-package smoke test passed.
- This prototype is not safe or certified for real emergency dispatch. Live roads/traffic, unit telemetry, dispatch rules, human authorization, authentication, audit trails, privacy/security review, failover, and field validation remain outside scope.
