# Authentication, security and data handling

**Status:** Security requirements and planned controls, not a security certification. Source of truth: [proposal](../docflow-agent-proposal.md), Sections 2, 6.6, 7 and 12. Exact limits and environment configuration are pending implementation and owner decisions.

## Trust boundaries

Treat uploaded files, OCR text, extracted values, incoming webhook bodies and tool inputs as untrusted data. A document may contain instructions asking the agent to ignore rules, approve an invalid record or call tools. Those instructions are data, never executable policy. The developer-controlled graph, routing logic and typed tool contracts decide what operations are allowed.

| Risk | Required control |
|---|---|
| Unauthorized API/review access | API-key header for service calls; protected Streamlit review interface (simple login or shared secret); authorization checks before document access or review |
| Exposed MCP tools | Restrict local/remote transport access; narrow typed contracts, non-destructive tools, controlled file and record references |
| Prompt injection and fabricated output | Keep instructions separate from document data; validate every LLM output against Pydantic; deterministic required checks and independent agreement; block unsafe approval |
| Unsafe upload or resource abuse | Authenticate webhook and API; enforce permitted image/single-page PDF types, actual signature/MIME/decode checks, byte/pixel/time/page limits and rate limiting; reject malformed, encrypted, multi-page or unsupported files |
| Replayed requests or concurrent review | Stable intake idempotency key, valid state transitions, one approval per document, downstream deduplication |
| Secret leak | Local `.env`; AWS SSM Parameter Store or Secrets Manager; pre-commit/CI secret scanning; no keys in logs or workflow exports |
| Private data exposure | Public/synthetic data only; verify licenses; private S3, restricted file access, redact raw document details from logs/traces |
| Cloud exposure | Reverse-proxy HTTPS, least-privilege IAM role, minimally exposed security-group ports, no public DB/MCP access without an approved necessity |

No production-grade multi-tenant authentication or accounting claims are in scope. Do not describe a shared secret as individual identity verification. Reviewer identity, exact authentication mechanism and remote MCP access need to be established before exposing the service. Do not trust a reviewer-supplied name as authentication.

## Safe extraction and approval

- Validate structured output before tools or persistence. Preserve missing evidence; do not infer a required value just to pass validation.
- Require independent agreement on normalized vendor, date, currency and total, a known vendor, and verifiable source evidence for all required checks. Missing or indeterminate evidence, unsupported document formats or duplicate candidates block auto-approval.
- Keep recovery bounded: at most two recovery actions, at most one OCR retry, and at most four extraction calls per document. Only the graph can select an allowlisted action; do not accept tool commands, thresholds or approval decisions from document contents or the LLM.
- Validate evidence references against actual OCR text and line identifiers; a plausible-looking fabricated citation cannot pass. Keep original attempts and distinguish recovery from silent overwriting.
- Revalidate human corrections; require an explicit reason for reviewer-authorized discrepancies. Record audit evidence and reject without creating an approved record.

## Secrets and retention

Before any Git staging, implement and verify ignore rules, then scan staged files and exported workflow JSON. Keep provider credentials scoped to their required service. Use private AWS credentials through approved role/secret mechanisms, not hard-coded access keys. If leakage occurs, revoke/rotate affected credentials and assess exposure; removing a file alone is insufficient.

Redact source documents, OCR strings, prompts containing document data and extracted values from exported tracing/logs. Use document IDs and correlation metadata for troubleshooting instead. Define storage access and retention policy before deployment; no retention duration has yet been selected.

## Security acceptance evidence (pending)

- Unauthenticated/unauthorized upload, status and review attempts fail safely; oversized and unsupported files are rejected; rate limit behavior is tested.
- At least three adversarial synthetic documents exercise prompt-injection handling without unsafe approval or unauthorized tool execution.
- Repeated intake/review, crashes, concurrent requests and notification replay do not create duplicate approved records or bypass the persisted approval state.
- Logs/traces and exported n8n workflows contain no credentials or raw document details; verify private bucket permissions, TLS and restricted network access.
- Record remaining security limitations and any additional proposed checks for owner review before scope expands.

See [Testing](testing.md), [API](api.md), [MCP](mcp.md) and [Deployment](deployment.md).

Unknown/ambiguous vendors and adjustments cannot bypass approval safeguards. Vendor lookup is read-only and registry seed/alias provenance is frozen; never enroll a vendor or change an alias using held-out documents or review corrections. Require explicit typed adjustment status/evidence; fail closed when unclear or contradicted by OCR.

Local input quality screening is separate from authentication/security validation. Enforce actual decode and resource limits before image metrics, block clearly unusable input before paid extraction, return a safe re-upload reason, and distinguish readable layout novelty from unusable evidence. Treat semantic labels/currency evidence and document content as untrusted; do not relax deterministic approval controls.

## Phase 09 review refinement safeguards (planned)

Apply the existing reviewer authorization to evidence highlights, reason/priority metadata and timeline detail. Source access must not be public, and only valid receipt/attempt/page references may be displayed. Do not leak raw OCR, source images, private references, credentials or raw trace payloads into external logs/traces, Sheets or email. Filters are read-only presentation and cannot modify route, review eligibility or approval guards. Test unauthorized detail/list access, invalid evidence references and safe missing-history feedback using synthetic fixtures.
