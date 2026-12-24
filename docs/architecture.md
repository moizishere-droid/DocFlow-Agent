# Architecture and system design

**Status:** Planned design. The repository currently contains scaffolds; this document does not assert implemented behavior. The [project proposal](../docflow-agent-proposal.md), Sections 4 and 6, governs the design.

## Components and boundaries

| Component | Owns | Does not own |
|---|---|---|
| n8n | Authenticated intake, email review/completion/failure, deduplicated Sheets mirror | Extraction and approval business rules |
| FastAPI | Authentication, uploads, document lifecycle, job initiation and review resumption | LLM confidence-based approval |
| LangGraph | One stateful graph, evidenced extraction, failure diagnosis, adaptive guarded recovery and routing | Unbounded autonomous tool use |
| MCP server | Seven narrowly scoped tools for OCR, validation, lookup and persistence | Arbitrary shell, SQL or destructive operations |
| PostgreSQL | Metadata, intermediate evidence, reviews, approvals, runs, checkpoints | Original document bytes |
| Local files / private S3 | Original image/PDF bytes and controlled references | Approval decisions |
| Streamlit | Human review of documents and editable extracted fields | Bypassing API validation |
| LangSmith | Redacted tracing | Storage of raw document contents |

```mermaid
flowchart TD
    I[n8n intake] --> A[FastAPI upload]
    A --> P[Authenticated decode and limits]
    P --> J{Local quality gate}
    J -->|Clearly unusable| X[Reject / request clearer upload]
    J -->|Readable or borderline| O[OCR via MCP]
    O --> K{OCR readable?}
    K -->|Retry eligible| T[One alternate OCR profile]
    T --> O
    K -->|Unresolved unreadable| X
    K -->|Yes| E[Two independent evidence-backed extraction passes]
    E --> V[Required deterministic MCP checks]
    V --> D[Diagnose typed failure]
    D --> Q{Guarded route}
    Q -->|Repair eligible| F[Targeted field re-extraction]
    F --> V
    Q -->|Required evidence and agreement| S[Persist approval once]
    Q -->|Uncertain or blocked| H[Checkpoint and human review]
    H --> C[API resumes with review decision]
    C -->|Approve or validated correction| S
    C -->|Reject| X
    S --> N[n8n completion via API]
    N --> M[Google Sheets mirror + email]
    H --> Y[Review email via n8n]
```

The flow is logical, not an executable graph. A repair must compare the revised candidate with the unchanged independent extraction. Human-authorized exceptions require a recorded reason and validation evidence. Rejection never creates an approved record.

## State and routing

Expected graph state includes `doc_id`, `file_uri`, OCR attempt/line evidence, both independent extraction passes, final machine candidate, validation report, failure codes, eligible/selected/rejected actions, route, review decision, recovery budget, errors, spend and trace ID. Checkpoints preserve resumable state and DB records preserve evidence lineage.

- **Unreadable rejection:** authenticated intake validates decode/limits then runs inexpensive local quality screening before paid extraction. Clearly unusable input receives re-upload guidance; borderline goes through local OCR with at most one alternate preprocessing retry. Unfamiliar readable layout continues; readable missing required evidence requires review, optional fields may remain null. Phase 03 calibrated the local thresholds and selected fixed PaddleOCR PP-OCRv5 mobile; original input by default, one optional resize trial for missing required evidence. Graph/API integration is pending.
- **Auto-approval:** only supported itemized tax-exclusive format; verified vendor/date/currency/total evidence and complete arithmetic (subtotal, explicit tax/zero, line amounts); known vendor, clear duplicate check and normalized independent agreement. Missing, unsupported or indeterminate checks, unknown vendor or duplicate block approval. See proposal Section 6.3 for full policy.
- **Adaptive repair:** deterministic diagnosis selects eligible action (OCR retry, focused field repair, appropriate validator/lookup). LLM may suggest a disputed field in the repair output; action enum and guards constrain it. At most two total recovery attempts including at most one OCR retry, no extra planner calls. Revalidate all required checks and compare unchanged independent pass.
- **Human review:** checkpoint and interrupt when a candidate cannot be safely auto-approved. Validate reviewer corrections and record who made the decision, when and why an exception was authorized.

Numeric tolerances, OCR and matching thresholds are set using dev evidence; do not loosen required evidence merely to increase automation. Never route on verbal LLM confidence or invent corrected amounts.

## Human-review interface

The intended Streamlit page lists pending documents; presents authorized image/PDF access alongside extracted fields and validation reasons; supports approval, correction and rejection; and shows outcome/error feedback. It calls authenticated API operations rather than writing approvals directly to the database. Detailed UI layout and final authentication choice remain pending.

## Reliability and scaling

Accept uploads only after a durable PostgreSQL job record; bounded same-service processing with claim/reconciliation on restart rather than memory-only jobs. Tie graph thread identity to document/run; interrupted nodes may replay. Stable intake key, database uniqueness and transactional review claim prevent duplicate approvals; durable delivery state allows Sheets/email replay without reprocessing. Verify restart/resume and concurrent reviews. Start with EC2/Compose; independent workers/queue, ECS/RDS only if measured need and owner approval.

## Verification and references

Architecture verification requires adaptive action/trajectory and evidence tests, actual MCP client tests, restart and local review resume, integration/replay checks and AWS smoke test. All pending. `architecture.mmd` is the planned diagram source; render and verify the actual `architecture.png` in Milestone 4 (Weeks 7-8). See [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) for replay semantics.

See [Database](database.md), [API](api.md), [MCP](mcp.md), [Security](security.md), and [Deployment](deployment.md).

Core release supports authenticated single-image/single-page PDF intake only; unsupported or encrypted/multi-page files are rejected. On startup and periodically reconcile queued and expired claims, preserving attempt counters. Distinguish timeout/retry, invalid schema, failed repair and terminal system failure; never approve through failure. Check duplicate against distinct document IDs; serialize and reconcile Sheets upsert on stable document ID. Full load/rollback/DVC hardening follows MVP.

The extraction envelope includes typed discount, service-charge, tip, other-fee and tax-inclusion states (including line-level discount), source spans and uncertainty; the validation node independently scans OCR for adjustment indicators and blocks unsupported/uncertain amounts. Vendor lookup consults the independently seeded registry; unknown or ambiguous results remain human review. Registry coverage and the actual approval funnel are evaluated separately.

Phase 04 international schema policy: reference-driven ISO 4217 codes/minor units with printed evidence and locale-aware Decimal parsing; no currency conversion. Contextual synonyms map to canonical fields with source spans, conflicting total/currency meanings stay review-only. No claim of universal language/layout accuracy.

### Phase 09 review-interface refinements (planned)

- Evidence panel: original authorized document, exact OCR span tied to the retained attempt/page/line, trustworthy coordinates only when available, printed vs independently computed totals and discrepancy reasons. Missing evidence is visible, not fabricated.
- Queue: deterministic reason/status and high/standard priority views from existing typed validation failures, stable oldest-first ordering per priority, including uncategorized and an all-reviews view. No change to the graph's route or strict approval guard.
- Timeline: show only persisted events/statuses from existing PostgreSQL job, run, checkpoint, validation, review and delivery metadata; stable timestamp/ID order, actual attempts preserved, replay duplicates suppressed. Explicit unavailable history and independent system/delivery failure states.
- All three use existing read-only status/list data and review auth. No new model calls, tools, workflows, event store or cloud services. Scope and spending ceilings are unchanged.

Phase 04 implements the local `ExtractionEnvelope` and `ValidationReport` contracts (`app/core/receipt_schema.py`, `app/core/validation.py`). Each field has exact literal value/label spans from a single retained OCR attempt, and local checks are distinct from final policy authorization. Graph picks/compares actual independent candidates later; APIs do not yet expose these contracts.
