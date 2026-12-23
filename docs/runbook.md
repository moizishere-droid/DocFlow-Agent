# Operations, monitoring and debugging runbook

**Status:** Planned operating procedures. Runtime services, alerts, backups and recovery paths are pending verification. Replace conceptual steps with tested commands, owners and contacts during Weeks 3–4. Start with the authorized environment and synthetic documents only.

## Observe the system

Use `/healthz` once implemented, Compose service status and redacted logs/traces to locate failures. Distinguish liveness (process is running) from readiness to accept work during the production-readiness review. Planned structured logs include request/document IDs, node name, duration, token usage and cost; LangSmith traces correlate document ID, route and revision. Export no raw document, OCR, sensitive prompt or extraction values. Planned run records persist cost, latency and route.

Monitor or review processing latency, failed/dead-letter work, pending-review age, backlog, retries, cost and host resource usage. Alert thresholds/ownership must be defined from measured operation and budget, not invented. Optional dashboard/extra metrics endpoint remains optional, not implemented scope.

## Triage

| Symptom | First checks | Safe response and verification |
|---|---|---|
| Service unavailable | Compose status, process logs, DB connectivity, health | Diagnose dependency/config; restore approved release; rerun synthetic smoke test |
| Upload refused | Auth, file type/size, rate limit, safe API error | Fix caller/config under approved limits; do not bypass validation |
| OCR unreadable / wrong extraction | Route, OCR metadata, format and dev fixture | Reject or review per policy; reproduce on dev/synthetic data, not held-out test |
| Repeated validation failure | Check statuses, candidate agreement, bounded attempts | Human review if blocked; never lower thresholds during an incident to force approval |
| MCP connection fails | Selected transport, server/client version, endpoint/access configuration | Reproduce via approved real client; fix connection; revalidate affected candidate |
| Review stuck | Document state, checkpoint identity, authorized API response | Resume once using supported review path; inspect conflicts; never manually set approved status |
| Duplicate candidate / repeated intake | Intake key, document ID, business duplicate evidence | Keep approval blocked where required; verify idempotency; do not remove duplicate checks |
| Completion not delivered | Approval state vs delivery state, n8n failure/dead-letter, destination auth | Retry delivery for same document ID without reprocessing or duplicating approval |
| High latency or elevated cost | Run IDs, node durations, OCR/provider calls, retries, host utilization | Pause new paid evaluations if budget at risk; assess dev workload and bottleneck before proposing scaling |
| Credential/data leak | Scope of exposure, source, safe audit metadata | Restrict access, revoke/rotate affected credentials, preserve permitted evidence, notify owner; verify redaction and access afterward |

## Useful local diagnostics (target)

Once Compose exists and is configured, run from project root:

```bash
docker compose ps
docker compose logs --tail 100
pytest -q
ruff check .
```

Inspect logs only locally in an authorized context and redact before sharing. Exact service-specific health, MCP client and n8n replay commands must be populated when verified. Do not expose secrets when printing environment variables. Never run frozen test evaluation to debug production behavior.

## Explicit failure handling and reconciliation

On startup and periodically, reconcile durable queued jobs and expired processing claims; claim transactionally and resume the recorded checkpoint or idempotent stage. Do not resume pending human review automatically. Persist consumed attempts before calls; distinguish retryable timeout/rate limit, invalid structured output, readable failed repair and terminal system failure. Retry only an eligible operation with budget; if invalid or repair exhausted, route readable cases to review, and exhausted dependency failures to visible failure/alert. Unknown API charge or delivery outcome requires reconciliation before repeat. Exclude current doc_id from business-duplicate check. Serialize Sheets delivery per doc_id; look up existing ID after ambiguous timeout before update/insert, never blindly append. Email may repeat externally; no reapproval.

## Incident and recovery sequence

1. Establish scope, affected document/run IDs, version, symptoms, time and whether any records may have been incorrectly approved. Pause new intake or unsafe delivery if necessary using the approved controls; notify the owner.
2. Preserve allowed metadata and original evidence, distinguish temporary dependency failures from unsafe/incorrect outcomes, and prioritize preventing duplicate or incorrect approvals. Do not rewrite audit history.
3. Choose controlled remediation: correct configuration, retry an eligible delivery, restore a verified checkpoint, or roll back compatible release. Avoid manual DB edits and destructive recovery without explicit owner approval.
4. Revalidate with synthetic smoke test, record retrieval, pending-review resumption and duplicate/replay checks. For backup restoration, verify file references as well as DB state. Record data loss or unresolved items if any, rather than claim successful recovery without evidence.
5. Document incident timeline, cause, corrective action, verification and follow-up test/report. Revisit policy only through dev experiments and owner decisions. Service recovery is distinct from a new evaluation claim.

## Operational check cadence

Before MVP release: review CI, smoke, restart/replay, backup/stop notes and budget. Formal restore and rollback rehearsal and load testing are post-MVP. During demo operation: check service health, review backlog, delivery failures and billing. After demo: stop authorized resources or follow the verified teardown procedure; retain only authorized artifacts. Exact schedules, owners, alert responses and recovery-time objectives remain pending; no uptime or recovery guarantee is claimed.

See [Deployment](deployment.md), [Integrations](integrations.md), [Security](security.md) and [Testing](testing.md).

Low auto-approval coverage: distinguish legitimate unknown-vendor review from failed extraction or false vendor match. Review the measured dev eligibility funnel and evidence; do not weaken the registry rule, enroll held-out vendors or force a tax/adjustment calculation. Use versioned dev changes only; holdout claims require untouched evaluation.
