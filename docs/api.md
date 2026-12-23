# FastAPI contract

**Status:** Proposed interface from [proposal](../docflow-agent-proposal.md), Sections 6.4 and 6.6. Routes are scaffolded, not executable. Native OpenAPI schema becomes the authoritative implemented contract after verification.

## Endpoints

| Method and path | Purpose | Intended response |
|---|---|---|
| `POST /v1/documents` | Authenticated multipart upload; durable acceptance | `{doc_id, status: queued}` |
| `GET /v1/documents/{id}` | Retrieve authorized document state | Status, extraction, validation report, route, trace ID and safe source evidence/timeline detail (planned) |
| `GET /v1/documents?status=` | List documents by status for review | Authorized matching documents with typed reason and deterministic display priority (planned) |
| `POST /v1/documents/{id}/review` | Resume checkpointed review | Resulting document state or explicit error |
| `GET /healthz` | Health check | Service health response |

The runtime will define exact multipart field names, API-key header name, HTTP status codes, error schema, pagination behavior (if needed), and readiness behavior. These are not implemented guarantees or owner-approved defaults.

## Contract details

**Upload:** authenticate webhook and API; validate signature/MIME and actual decode, byte/pixel/time limits, permitted image or single-page PDF. Reject multi-page, encrypted or malformed PDFs explicitly before processing; do not silently discard pages. Run the Phase 03 dev-calibrated local quality screen for severe blur/resolution/exposure after decode and limits. Clearly unusable input receives actionable re-upload guidance and no paid extraction; readable unfamiliar layout continues. Borderline input can reach local OCR with existing bounded retry. Distinguish readable incomplete documents (review) from unusable evidence (re-upload) and dependency failures. Exact response codes and safe reason fields are pending Phase 09 implementation. Authenticated n8n webhook supplies stable intake key; confirm header when implementing. Persist file reference and queued lifecycle before acknowledging. Use bounded same-service execution with DB claim/restart reconciliation; return existing document ID for valid retry, conflict for key reuse with different content. Acceptance is not approval. Separate queue infrastructure deferred until measured need.

**Status/list:** protect document metadata, extracted fields and file access using the agreed authorization model. Do not expose raw files through public object URLs. Pending-review filtering must match actual persisted lifecycle state.

**Review:** the proposed body is:

```json
{
  "decision": "correct",
  "corrections": {"total": "12.50"},
  "reviewer": "synthetic-reviewer"
}
```

This is an illustrative synthetic payload, not a tested response. Decisions are `approve`, `correct`, `reject`. Authenticate reviewer; check pending state/version and atomically accept one decision for the intended checkpoint thread. Revalidate corrections with source/reviewer evidence; a permitted unresolved discrepancy requires explicit reason. Record original machine candidate separately. Reject never persists approval. Exact reason field and review identity implementation remain pending; untrusted reviewer string is not authentication.

**Errors:** distinguish malformed inputs, authentication failures, missing documents, oversize or unsupported uploads, conflicts such as invalid review state, and service/dependency failures. Use safe, consistent errors and correlation IDs; never return stack traces, secrets, raw OCR or private file references in error messages. Define retryable versus terminal outcomes in the actual contract before connecting n8n.

## Source locations

`app/api/main.py`, `app/api/auth.py`, `app/api/schemas.py`, `app/api/routes/documents.py`, `app/api/routes/health.py`; API tests under `tests/api/`.

## Verification gate (pending)

Verify the documented request/response contract with the actual FastAPI OpenAPI schema; test every route, unauthenticated and invalid submissions, upload limits, safe errors, replayed intake, pending-review resumption, rejected decisions and conflicting/repeated reviews. Confirm health behavior and record example responses using synthetic fixtures only.

See [Security](security.md), [Database](database.md) and [Integrations](integrations.md).

Review/status extraction contracts must expose explicit adjustment fields (discount, line discount, service charge, tip, other fee and tax inclusion) with observation state, nullable amount, scope/tax treatment and source evidence. Unknown/ambiguous adjustment or vendor evidence remains review-only. Exact JSON contract is pending implementation.

## Phase 09 review presentation (planned)

Use the existing authorized list/detail operations for status/reason/priority filtering and timeline/evidence display; exact response fields and optional query parameters or local filtering will be decided and tested in Phase 09. Expose literal OCR evidence, attempt/page/line references and reliable coordinates only where recorded, printed versus calculated diagnostics, and safe ordered recorded-event summaries. Unknown reasons and unavailable evidence/history must be explicit; priority is deterministic, display-only, with stable oldest-first ordering within tiers. Preserve review authorization and state/version checks. Do not expose raw trace payloads, private file URLs or evidence in errors, logs, Sheets or emails. No new endpoints or services are required for these refinements.
