# Phase 09 - API and Review Interface

Status: Pending. No implementation or measured results for this checkpoint.

**Planned work:** Connect FastAPI authenticated uploads/status/review and Streamlit reviewer workflow; verify file limits and single-page PDF support; integrate local quality gate and safe actionable re-upload messages before paid extraction. Add three read-only review refinements: source evidence highlighting, deterministic review priority/reason filters, and a persisted processing timeline.

## Key decisions

Owner-approved Phase 09 refinements (23 Dec 2026; planned, not implemented):

| Feature | Decision |
|---|---|
| Source evidence highlighting | Show extracted values beside the original receipt and exact OCR evidence (attempt/page/line and literal text). Highlight only trustworthy available coordinates; otherwise show the text reference or evidence-unavailable state. Show printed versus independently calculated totals and discrepancy reasons without replacing the source amount. |
| Review priority and reason filters | Group pending reviews deterministically using existing validation failure codes; filter by status, reason and high/standard priority. Document the severity mapping in Phase 09, with stable oldest-first ordering within priority. Retain an all-reviews view and visible uncategorized reasons. |
| Processing timeline | Show recorded intake, OCR, extraction, validation, bounded recovery, review decision, persistence and delivery statuses using existing PostgreSQL records. Order by recorded time and stable identifier; distinguish retries, system failure and delivery failure from approval/rejection. |

## Reasons and evidence

- Accountants can verify source values, focus on problematic receipts and understand the decision history without inspecting technical logs.
- Reuse existing OCR evidence, validator outcomes and persisted run/review/delivery state. No additional LLM calls or judge, agent, MCP tool, n8n workflow, database or external service.
- Preserve authenticated access, original evidence, review controls, approval rules and the US$6 LLM cap / US$100 annual AWS credit. No spending authorization.

## Alternatives and trade-offs

- Text-span evidence is a safe fallback when OCR coordinates are unavailable or unreliable; do not fabricate bounding boxes.
- Deterministic severity beats model-generated priority for reproducibility. Filters guide reviewers only; never change agent routing, automatically approve, hide unresolved blockers or bypass review authentication.
- Reconstruct recorded history from existing persistence rather than introduce an event-store service. Display only facts actually recorded; do not simulate missing steps or expose raw traces.

## Limitations and mitigation

- Evidence is not a guarantee of correctness; display exact source, normalized value and independent calculation distinctly.
- Missing history or unclassified reasons must be explicit. De-duplicate replayed representations of the same logical event, while preserving actual attempts.
- Access to source images, OCR spans and review history is restricted to authorized reviewers; never export raw evidence to logs, traces, Sheets or notification emails.
- Acceptance tests and notebook experiments remain pending until Phase 09. Phase 03 is unchanged.
