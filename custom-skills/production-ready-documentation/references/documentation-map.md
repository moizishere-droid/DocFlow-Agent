# Documentation map

Use this as a selection aid for a production-oriented project documentation audit. The suggested filenames are examples, not a mandatory layout. Prefer existing equivalent files and the project's own documentation scheme.

| Document | Put here | Evidence to inspect |
|---|---|---|
| README.md | Purpose, status, scope, quick start, architecture overview, key verified results, limitations, doc index | Source entry points, compose/config, reports |
| ARCHITECTURE.md | Components, boundaries, data/control flow, dependencies, failure paths, diagram source | Source modules, workflow definitions, service configuration |
| DECISIONS.md | Decision, status, options, rationale, trade-offs, evidence, owner approval where applicable | Experiments, proposals, decision history |
| API.md | Interfaces, auth, request/response schemas, status/error codes, examples | Routers, OpenAPI/schema, API tests |
| DATA.md | Dataset provenance, license, versions, schemas, split policy, privacy, artifacts | Dataset manifests, preparation scripts, storage config |
| CONFIGURATION.md | Required settings, defaults where verified, environment separation, secret handling | Example environment file, config loader, deployment notes |
| SECURITY.md | Threat model, boundaries, implemented protections, unresolved risks, reporting channel if configured | Auth, input validation, policies, tests; do not claim certification |
| TESTING.md | Test layers, commands, mocks, regression fixtures, CI checks, known gaps | Tests, CI configuration, observed test output |
| EVALUATION.md or RESULTS.md | Protocol, baseline comparison, metric definitions, observed result artifacts, failure analysis | Scoring script, split manifest, actual run outputs |
| DEPLOYMENT.md | Build, release, prerequisites, health checks, rollback, cost/resource constraints | Docker, CI/CD, deployment config, verified deployment logs |
| RUNBOOK.md | Symptoms, diagnostic steps, monitoring, recovery, escalation, data/backup restore and rollback | Actual logs, health/readiness checks, verified recovery procedures |
| CONTRIBUTING.md | Setup, style, test commands, scope, change review, contribution conventions | Project instructions, tool config, CI |

Additional documents such as changelog, model card, license, and incident report are useful when applicable or requested. Do not fabricate a license, incident, on-call rotation, SLA, security control, or operational process that has not been adopted.

## Report structure

For an experiment or milestone report, include the objective, methods and inputs, commands, actual results with evidence paths, decisions, verification status, limitations, and pending work. For a short interview decision summary, focus on what was chosen, why, alternatives, trade-offs, evidence, and limitations. Link to detailed reports instead of reproducing them.

Use these status labels when evidence is incomplete:

- Verified: direct, applicable evidence was observed.
- Implemented, not verified: source exists but the check was not executed or did not complete.
- Planned: approved or proposed work without implementation evidence.
- Not applicable: justified by project scope.
