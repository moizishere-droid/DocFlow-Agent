# Database and persistence

**Status:** Logical schema specification; models, migrations and constraints are not yet implemented. Source of truth: [proposal](../docflow-agent-proposal.md), Sections 6.4, 6.7 and 6.8.

## Storage responsibilities

PostgreSQL stores document metadata, intermediate extraction evidence, validation, human review, vendor data, approved records, run metadata and graph checkpoints. Original image/PDF bytes are kept in a controlled local directory during development and private S3 in AWS. Store a file reference rather than embedding file bytes in the relational database.

| Logical entity | Intended content and relationship |
|---|---|
| `documents` | Document ID, file reference, lifecycle, unique intake key, claim/recovery status and timestamps |
| `extractions` | Document reference, pass/candidate, typed source evidence (OCR attempt/line references); preserve independent and repaired candidates |
| `validations` | Candidate/document reference, check status including indeterminate, discrepancy and evidence checks |
| `reviews` | Document reference, reviewer, decision, corrections, decision time and exception reason if needed |
| `runs` | Document/run identity, trace ID, route, typed failure/action trajectory, attempts, token usage, cost and latency |
| `vendors` | Synthetic vendor master data used for lookup |
| Approved record and delivery state | Exactly one approved candidate/evidence per document; independent Sheets and email delivery state and replay identifiers |
| Graph checkpoint tables | Persistence managed by the selected LangGraph PostgreSQL checkpointer |

The table above is a logical model, not a migration contract. Physical column names, types beyond the extraction schema, indexes and the representation of delivery/approval state will be finalized in the database milestone and documented from the actual migrations.

## Data integrity and lifecycle

- Use Pydantic structured extraction validation before storage; monetary values use decimal semantics rather than binary floating-point arithmetic. Preserve missing values instead of guessing them.
- Map explicit valid transitions (accepted/queued, processing, pending review, approved/rejected or retryable/terminal system failure); exact enum pending. A durable accepted job survives restart; claim it transactionally and reconcile queued and expired claims on startup and periodically from persisted state/checkpoints; preserve attempt counters and avoid resuming pending review automatically. Avoid memory-only job acceptance. Verify review state/version under a transaction before resuming.
- Deduplicate retries of the same upload using the stable intake key. Distinguish this from the business duplicate check on vendor, date and total; a candidate duplicate blocks auto-approval, not necessarily intake. Exclude the current document ID from business duplicate query even on restart; include currency and distinct approved/pending record IDs under frozen policy.
- Persist approval once per document ID and enforce that invariant under concurrent requests. Serialize auto-approval by normalized vendor/date/currency/total fingerprint and recheck distinct candidates in the approval transaction to avoid races. Legitimate distinct human-reviewed purchases must not be rejected solely by a fingerprint uniqueness constraint. Keep original candidate, final machine candidate and reviewer-corrected outcome distinguishable.
- A rejection must not create an approved record. A reviewer-authorized unresolved discrepancy requires a reason with the original validation report.
- Separate approval and completion delivery state. Commit approval and durable delivery intent together; retry Sheets/email independently by document ID without recreating approved records. PostgreSQL remains authoritative, not Sheets. Do not promise exactly-once external delivery; serialize Sheets updates by document ID; query existing ID before write and reconcile uncertain responses before retry. Test idempotent mirror and tracked email retries (at-least-once external delivery).
- Use transactional boundaries for related writes; verify crash behavior between persistence and completion notification rather than assuming they are atomic across services.

## Migration and data handling

Planned sources: `app/db/models.py`, `app/db/session.py`, `app/db/migrations/` and `alembic.ini`. SQLAlchemy and Alembic versions will be pinned when selected. Keep schema changes in reviewed migrations; rehearse against a restored database in later hardening. The target command is `alembic upgrade head` (configuration currently pending).

Never commit real or raw documents/datasets. Use controlled synthetic vendor data and redact document fields from logs and exported traces. Access, retention and backup details must be defined in the relevant security/deployment phase; no retention period or recovery objective has been approved.

## Acceptance evidence (pending)

- Migration succeeds on clean PostgreSQL; restored prior-version migration verification is later hardening.
- Graph checkpoints survive a restart; human review resumes the intended run once.
- Simultaneous reviews/retried writes do not duplicate approvals; invalid transitions and rejected documents cannot persist approved records.
- Later hardening: synthetic backup/restore verifies database relationships, authorized file references and record retrieval.

See [Architecture](architecture.md), [Testing](testing.md) and [Runbook](runbook.md).

Extraction and validation records preserve adjustment fields/status, line scope, tax treatment, source spans, and vendor-resolution reason. Registry seed provenance is independent of measured dev/holdout, frozen with aliases and matching policy; never auto-enroll test vendors. No new persistence service or tool.

## Phase 09 review projections (planned)

Derive read-only source evidence, reason/priority and timeline views from existing extraction, validation, run, checkpoint, review and delivery records. Associate source spans and any trustworthy coordinates with the retained OCR attempt and document page. Project existing stable timestamps/identifiers into an ordered timeline, suppress duplicate logical entries from replay and distinguish actual attempts from delivery retries. Show absent history explicitly. The approval record remains authoritative; failed notification does not invalidate an approval. No new datastore, event-store service or independent approval state; any minimal physical fields must be justified during normal database implementation.
