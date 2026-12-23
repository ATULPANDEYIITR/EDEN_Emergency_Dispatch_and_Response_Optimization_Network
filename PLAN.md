# EDEN implementation plan

## Definition of done

- [x] Preserve the initial repository state before implementation.
- [x] Define the product as a local emergency-response dispatch planning reference implementation.
- [x] Implement incident and response-unit models with strict validation.
- [x] Implement P1–P4 incident ordering, capability matching, unit availability checks, distance/ETA ranking, and unassigned reporting.
- [x] Provide a dependency-free Python CLI and packaged sample scenario.
- [x] Keep the C++17 target functional and testable.
- [x] Add unit and CLI integration tests for core rules and invalid input.
- [x] Add lint, test, and build automation for Python and C++.
- [x] Add reproducible local and container setup instructions.
- [x] Document assumptions, limitations, configuration, security boundaries, and troubleshooting.
- [x] Verify GitHub Actions passes on the pushed default-branch commit, including Python 3.10–3.13 and C++17 checks.
- [x] Verify a fresh GitHub-hosted checkout can run the automated Python test/build checks and C++ build/test.
- [ ] Create and publish backup and release tags (tag creation is not exposed by the connected GitHub action set).
- [ ] Conduct a deployment-specific safety, security, privacy, and field validation before any operational use.

## Prioritized milestones

1. **P0 - Repository baseline and preservation:** verify repository permissions and default branch; retain the untouched initial commit.
2. **P1 - Dispatch engine:** build validated models, distance/ETA calculation, priority ordering, and constrained assignment.
3. **P1 - Verification:** add repeatable Python and C++ tests for successful allocation, constraints, ties, invalid data, and CLI behavior.
4. **P2 - Delivery quality:** provide packaging, CI, container build, configuration reference, and complete developer documentation.
5. **P3 - Operational readiness:** only after real integrations and independent review, address authentication, authorization, audit, live routing/traffic/telemetry, resilience, privacy, and safety validation.

## Decisions and assumptions

- Python is the primary application language because it supports a small, dependency-free CLI and testable domain model. The existing C++ target remains as an independent reference example.
- The dispatcher uses a deterministic greedy heuristic: incidents are ordered by priority and age; each incident receives the eligible unit with the lowest estimated total time.
- Travel distance is great-circle distance, not road distance. Speeds and preparation times are supplied by the scenario, not measured live.
- No web API, database, map provider, credentials, external service, paid service, or production data source was present or added.
- A planning result is advisory output only. It does not authorize dispatch or replace trained human decision-making.
