# EDEN implementation plan

## Definition of done

- [x] Preserve the initial repository state before implementation.
- [x] Define the product as a local emergency-response dispatch planning reference implementation.
- [x] Implement incident and response-unit models with strict validation.
- [x] Implement P1–P4 incident ordering, capability matching, unit availability checks, distance/ETA ranking, and unassigned reporting.
- [x] Provide a dependency-free Python CLI, version reporting, and packaged sample scenario.
- [x] Keep the C++17 target functional and validate its input limits consistently with Python.
- [x] Add 51 unit and CLI integration tests for dispatch rules, strict JSON, optimizer coverage, aggregate ETA, lexicographic tie-breaking, exhaustive-reference matching checks, workload limits, and scenario-preflight diagnostics.
- [x] Add lint, test, and build automation for Python and C++.
- [x] Add reproducible local and container setup instructions.
- [x] Document assumptions, limitations, configuration, security boundaries, and troubleshooting.
- [x] Verify the 0.4.0 tie-breaking and matching-reference refinement with GitHub Actions on Python 3.10–3.13 and C++17 (run 51233429572).
- [x] Add static scenario preflight diagnostics and the `validate --input` CLI command with unit and CLI integration tests.
- [x] Publish a Draft 2020-12 JSON Schema and contract tests that synchronize its fields and constraints with the Python loader and domain models.
- [x] Verify the 0.5.0 preflight diagnostics release candidate with GitHub Actions on Python 3.10–3.13 and C++17 (run 52675412733; all five jobs passed).
- [ ] Create and publish backup and release tags (tag creation is not exposed by the connected GitHub action set).
- [ ] Conduct a deployment-specific safety, security, privacy, and field validation before any operational use.

## Prioritized milestones

1. **P0 - Repository baseline and preservation:** verify repository permissions and default branch; retain the untouched initial commit.
2. **P1 - Dispatch engine:** build validated models, distance/ETA calculation, priority ordering, and constrained assignment.
3. **P1 - Input hardening:** cap bytes read, reject duplicate keys/non-finite numbers/unknown fields, and return actionable record-indexed errors.
4. **P1 - Assignment optimisation:** maximise matching coverage per priority tier, then minimise aggregate ETA with deterministic tie-breaking.
5. **P1 - Verification:** maintain Python and C++ tests for successful allocation, constraints, malformed input, time zones, ties, and optimiser behavior.
6. **P2 - Delivery quality:** provide packaging, CI, container configuration, version reporting, and complete developer documentation.
7. **P3 - Operational readiness:** only after real integrations and independent review, address authentication, authorization, audit, live routing/traffic/telemetry, resilience, privacy, and safety validation.

## Decisions and assumptions

- Python is the primary application language because it supports a small, dependency-free CLI and testable domain model. The existing C++ target remains as an independent reference example.
- The dispatcher processes P1 through P4 in separate tiers. Within a tier, a min-cost maximum matching first maximizes assigned incidents and then minimizes total estimated response time. Equal-cost solutions prefer the lexicographically oldest incident subset, then stable unit ordering.
- Travel distance is great-circle distance, not road distance. Speeds and preparation times are supplied by the scenario, not measured live.
- Scenario JSON is treated as a strict contract. Unknown keys and duplicate keys are rejected to prevent silent typos or parser ambiguity.
- Workload is bounded to 500 incidents per priority tier and 50,000 eligible incident/unit pairs per tier.
- No web API, database, map provider, credentials, external service, paid service, or production data source was present or added.
- A planning result is advisory output only. It does not authorize dispatch or replace trained human decision-making.
