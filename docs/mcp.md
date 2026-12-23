# Model Context Protocol integration

**Status:** Seven approved logical tool contracts; MCP server, client transport and tests are pending. Follow [proposal](../docflow-agent-proposal.md), Section 6.5. Verify current official Python MCP SDK, FastMCP and client adapter documentation before coding; pin versions and record the decision.

## Tool inventory (fixed scope)

| Tool | Intended typed input | Intended output |
|---|---|---|
| `extract_text` | Authorized document file URI; allowlisted OCR profile | OCR text, stable line identifiers and per-line OCR confidence |
| `validate_totals` | Structured extracted document | Check results, monetary discrepancies and unsupported adjustments/tax schemes; indeterminate evidence distinguished from pass |
| `validate_date` | Date and fixed evaluation/processing reference date | Parseability, plausibility and non-future check |
| `lookup_vendor` | Vendor name | Best normalized/fuzzy match, score or not found |
| `check_duplicate` | Authorized current document ID, normalized vendor, date, currency, total | Distinct candidate IDs excluding current document |
| `save_record` | Validated document, authorized status | Record ID, stable on same approved document retry |
| `get_record` | Authorized record ID | Stored record |

These are conceptual inputs and outputs, not final MCP JSON schemas. The implemented schema must use controlled document/record context for authorization and idempotency. Exact signatures and validation details will be captured after implementation. The optional vendor master resource in the proposal is not an eighth tool.

## Connection modes

| Mode | Environment | Verification |
|---|---|---|
| stdio | Local development and tests | Client launches/connects to `python -m app.mcp_server.stdio`; discover and call all seven tools through a real client |
| Streamable HTTP | Remote server in deployment | Implement `app/mcp_server/http.py`; verify supported transport, endpoint and restricted access locally in Milestone 3 (Weeks 5-6), then deployed in Milestone 4 (Weeks 7-8) |

The server entry point is planned in `app/mcp_server/server.py`. Tool modules are scaffolded under `app/mcp_server/tools/` (`ocr.py`, `validation.py`, `vendors.py`, `records.py`). Do not invent transport URLs, initialization methods or adapter APIs before checking current official documents.

## Agent usage sequence

The LangGraph preprocess/OCR path calls `extract_text`; if warranted by OCR diagnostics, the graph may select one alternate allowlisted OCR profile before the independent LLM extraction passes. Validation invokes `validate_totals`, `validate_date`, `lookup_vendor` and `check_duplicate` as applicable under the approved policy. The graph diagnoses failures and selects an allowlisted targeted recovery, revalidation or human review; the model may suggest a structured repair but cannot execute arbitrary tools or approve. Compare revised candidates against the unchanged independent extraction and actual OCR evidence. `save_record` persists an authorized outcome idempotently, and `get_record` retrieves an authorized record. `save_record` must not bypass approval policy or accept model-provided authorization. Overall limits: two recovery actions, one OCR retry at most, four LLM extraction calls at most. No eighth tool or separate planning agent.

## Tool safety and error handling

- Validate inputs and typed outputs at the boundary. Reject uncontrolled file paths/record identifiers and do not offer arbitrary SQL, shell or destructive tools.
- Treat OCR/tool output as data; never pass it as higher-priority instructions. Capture validation failure or missing evidence distinctly from success.
- Make tools retry-safe and persistence idempotent; define safe transient-error handling and bounded retries. Never turn a tool failure into a successful required check.
- Return only required data. Use redacted correlation information in logs; keep raw OCR and extracted values out of exported tracing.

## Acceptance (pending)

Test each tool on valid and invalid synthetic inputs, missing/ambiguous evidence, duplicate candidates and retried persistence. Verify actual tool discovery and invocation over stdio; then verify Streamable HTTP with the selected client, authentication/access restriction, errors and reconnect behavior. Record official API references, pinned versions, actual schemas and commands in the Milestone 2/3 reports.

See [Architecture](architecture.md), [Security](security.md) and [Testing](testing.md).

Existing `validate_totals` consumes typed receipt/line-level adjustment and tax-inclusion status/evidence; check deterministic OCR indicators and fail closed on unsupported or uncertain treatment. It does not add a new tool or auto-approve adjusted receipts. Existing `lookup_vendor` reads only the independent registry and returns unknown/ambiguous rather than auto-enrolling.
