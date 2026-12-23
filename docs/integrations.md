# Integrations and automation

**Status:** Integration contracts and planned workflows; no workflow exports or services have been verified. Follow [proposal](../docflow-agent-proposal.md), Sections 4, 6.7 and 10. Verify currently supported official APIs before implementation and record versions.

## n8n workflows (fixed scope)

| Export file under `n8n/workflows/` | Trigger and action | Required retry behavior |
|---|---|---|
| `intake.json` | Webhook intake (initial design default); call `POST /v1/documents`; retain document ID | Same intake key for repeated upload; retry transient API failures and record exhausted failures |
| `review_notification.json` | API event for required human review; email the authorized reviewer a protected review link | Retry delivery without resuming or approving the graph |
| `completion.json` | Approved-record completion webhook; mirror PostgreSQL record to Google Sheets and send success email | Deduplicate by document ID; track each destination separately and retry delivery independently from approval |
| `failure_alert.json` | Error workflow; notify with document ID, safe errors and correlation metadata | Record unresolved failures for controlled replay; avoid leaking document data |

The four JSON files are currently empty placeholders. n8n owns automation and delivery, not validation or approval decisions. Exact triggers, callback authentication, payloads, retry settings and dead-letter representation must be validated during Milestone 3 (Weeks 5-6). Never include credentials in workflow exports.

## Service boundaries

| Integration | Contract / responsibility | Verification |
|---|---|---|
| OCR provider | Image/PDF preprocessing and OCR; selected via dev comparison | Measure accuracy and unreadable behavior separately from LLM errors |
| LLM provider | Provider-agnostic wrapper, evidence-linked structured output, two independent passes plus bounded targeted recovery, token/cost tracking | Schema validation, cached tests, explicit US$6 total project cap |
| Streamlit → FastAPI | Pending documents, authorized preview, validated review decisions | Pause/resume, correct/reject, conflicting/retried review |
| Graph → MCP | Typed tool calls through verified client adapter | Real-client stdio and Streamable HTTP tests |
| PostgreSQL | Authoritative metadata, records, checkpoints, processing and delivery state | Migration, restart, idempotency, restore |
| Google Sheets | Reporting mirror of approved records only; never the source of approval truth | Serialize per document ID, query ID column, update existing row or insert only when absent, reconcile ambiguous result before retry; restricted access |
| Email | Review, completion and failure alerts (not an intake dependency) | Retry independently, protect review links, no sensitive document contents |
| Local file storage → S3 | Controlled file references, private original documents | Authorized access and denial of public access |
| LangSmith | Redacted trace tagged by document ID, route and Git SHA; structured metadata | Confirm trace correlation and redaction of raw document/prompt fields |

## Confirmed integrations and implementation gates

Email notifications and PostgreSQL plus a Google Sheets reporting mirror are owner-confirmed. Webhook-first intake is the initial design default; other intake channels are not required. Select OCR and the single LLM using dev evidence; use the same selected model for B2 and B3. Actual email service, accounts, credentials and transport settings are implementation-time preflight decisions. Record versions and final settings in [decision log](decisions.md). Do not create accounts, buy services, or commit credentials as part of documentation.

## Failure and acceptance checks (pending)

Verify four workflows with authorized synthetic payloads: intake accepted, approval completion, review-needed notification, and failure alert. Exercise duplicate webhook delivery, timeouts, dependency failures and restart mid-run. Demonstrate that replaying notification/delivery does not reprocess or recreate approval, and that dead-letter items can be diagnosed and safely retried. Log IDs, safe errors, status and outcomes; never log document contents. Record actual workflow import/setup commands and evidence in the Milestone 3 report.

See [API](api.md), [MCP](mcp.md), [Runbook](runbook.md), and [Security](security.md).
