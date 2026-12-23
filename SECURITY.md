# Security policy

## Scope
EDEN 0.1.0 is a local scenario-processing prototype. It does not expose a network listener, persist operational records, authenticate users, or connect to emergency-service systems.

## Safe operation
- Use synthetic or appropriately de-identified scenario data.
- Do not place credentials, personal information, patient records, or live incident data in source control or sample fixtures.
- Treat generated assignments and ETAs as illustrative planning output only.
- Validate dependencies, infrastructure, access controls, privacy obligations, operational procedures, and failure modes before adapting this project for a real environment.

## Reporting
Report suspected vulnerabilities through a private security advisory in the repository where GitHub private vulnerability reporting is enabled. Do not publish sensitive exploit details in a public issue.
