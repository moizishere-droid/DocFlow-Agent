# Phase 09 - API and Review Interface

Status: Pending. No implementation or measured results for this checkpoint.

**Planned work:** Connect FastAPI authenticated uploads/status/review and Streamlit reviewer workflow; verify file limits and single-page PDF support; integrate local quality gate and safe actionable re-upload messages before paid extraction. Add three read-only review refinements: source evidence highlighting, deterministic review priority/reason filters, and a persisted processing timeline.

## Research and methods

Planned: inspect existing OCR attempt/page/line references, typed validator findings, and durable document/run/review/delivery records. Use local synthetic fixtures to test the review UI; define the priority mapping before tests. No extra paid model calls.

## Implementation and verification

Pending acceptance checklist (not executed):

- [ ] Authorized reviewer sees original document, extracted value, exact source evidence, and validated printed-versus-calculated total discrepancy. Valid coordinates highlight the correct attempt/page; missing, invalid or unrelated coordinates degrade to exact text/line reference or unavailable.
- [ ] Pending review queue supports status, reason and priority filters with documented deterministic severity, visible uncategorized reasons, an unfiltered view and stable oldest-first ordering within tiers. Routing, approval and review guards do not change.
- [ ] Timeline shows only recorded events in stable time order, differentiates attempts, review/persistence and delivery failures, avoids duplicate logical entries on replay, and handles restart or missing history safely.
- [ ] Unauthorized users cannot access receipt evidence, timeline or review metadata. Errors, logs, traces, email and Sheets remain free of raw OCR/source evidence.
- [ ] Existing upload quality and re-upload behavior, single-page PDF limits, authenticated API operations, review resumption, correction/rejection and idempotency checks pass. No extra model calls, MCP tools, n8n workflows or services.

## Measured results

Pending; no experiments or UI acceptance results yet.

## Limitations

Coordinates and exact historical events depend on recorded evidence; unavailable details must be labeled, never guessed. Severity is a presentation aid, not an approval signal. Existing scope and US$6 LLM cap / US$100 annual AWS credit remain unchanged.

## Evidence and reproduction

Pending: store synthetic fixture-based screenshots (no private receipts), executed notebook cells, automated test outputs and recorded commands here after Phase 09 implementation.
