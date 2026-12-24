# Testing and quality assurance

**Status:** Test strategy and acceptance checklist. Test directories and CI workflow are scaffolded; no passing suite or coverage figure is claimed. Source of truth: [proposal](../docflow-agent-proposal.md), Sections 7, 11 and 15.

## Test layers

| Layer / location | Cases to implement | Dependencies |
|---|---|---|
| `tests/unit/` | Pydantic parsing; decimal totals and discrepancies; missing/indeterminate checks; valid/invalid/future dates; vendor lookup; duplicate logic; routing rules | Synthetic inputs, deterministic logic |
| `tests/tool/` | All seven typed MCP tools, discovery, validation, controlled access, idempotency, transient/terminal errors | Real local MCP client; mock expensive dependencies |
| `tests/graph/` | Auto-approve only with required source evidence, agreement, known vendor and checks; adaptive recovery selection, allowed/forbidden trajectories, repair success/failure and exhaustion; distinct review, rejection and system failure | Mocked or cached LLM, controlled tool outputs |
| `tests/api/` | Upload, list, status, health, review-resume, authentication failure, oversized/unsupported content, invalid transitions and conflicts | Test DB, synthetic fixture, no live provider cost |
| `tests/regression/` | Golden examples from dev; expected key fields and trajectory; stable scoring threshold | Cached LLM responses, versioned permitted metadata |
| Integration | End-to-end local intake, pause/checkpoint/restart/resume, persistence, automation and delivery retries | Compose services, synthetic fixture |
| Operational | Core smoke, clean migration and restart/replay; restore, rollback, load checks later | Authorized local/AWS environment |

Write deterministic validators and routing tests before implementation. Test both positive and negative outcomes, including absent or fabricated source references, two-pass disagreement (vendor, date, currency, total), both passes agreeing on a value that violates rules, unknown vendors, duplicates, unsupported formats, repair exhaustion and tool failures. Verify exact OCR evidence normalization for each monetary field; a repair cannot substitute a calculated amount just to pass totals. Assert no more than two recovery actions, one OCR retry and four extraction calls, and that the graph only selects eligible recovery actions. A retry cannot remove an unresolved approval blocker; revalidation must pass. Never use the frozen test set for regression tuning.

## Security and recovery cases

- Include at least three adversarial documents containing embedded prompt-injection attempts. Verify that OCR content cannot modify instructions, expand tool access or force approval.
- Confirm allowed upload types, size and auth limits; safe errors; redacted logs; private document and tool access.
- Verify simultaneous review submissions, repeated intake keys, repeated record saves, restart mid-processing and notification replay; reconcile abandoned processing claims and incomplete deliveries from PostgreSQL. A rejection cannot create approval; completed deliveries cannot be duplicated by retries. Check Google Sheets failure and email failure separately without rolling back or duplicating the approval.
- Test that a correction is schema validated and rerun through checks. An unresolved discrepancy approved by a reviewer requires a retained reason.
- Exercise interrupted dependency calls, malformed output, repair exhaustion, restart/replay and single-page upload vs explicit multi-page rejection. Test self-duplicate exclusion, distinct duplicates, ambiguous Sheets response reconciliation, locale parsing, unsupported adjusted/inclusive totals. Later: migration, backup restoration, rollback and load.

## Quality commands (target)

```bash
ruff check . && ruff format --check .
pytest -q
pytest -q tests/regression
```

After the project is implemented, run these before finishing changes and record outcomes. Type annotations should be used where practical; optional static typing checks require the chosen tooling. GitHub Actions (`.github/workflows/ci.yml`) will run lint, tests, golden regression, Docker build and secret scanning with dependency caching. It must not require live LLM keys or automatically run the held-out evaluation on pull requests.

## Acceptance and regression evidence

Link each verification to the milestone report with date, revision, command, environment, fixture category, expected/actual outcome and limitations. Include explicit failures or skips. The golden threshold is determined and stored using dev evidence, not the test split. Record a failed pipeline as failed; do not add a CI badge until it points to actual results. Runtime and infrastructure checks require separately verified evidence and are not implied by unit-test success.

See [Implementation](implementation.md), [Evaluation](evaluation.md), [Security](security.md) and [Deployment](deployment.md).

## Refinement-specific tests (pending)
- Registry seeded independently of measured dev/holdout; test exact/approved alias, fuzzy ambiguity, false match, missing evidence, unknown vendors and distinct legitimate purchases. Record dev registry coverage before the paid pilot, then B3 actual coverage/eligibility/approval separately.
- Test adjustment statuses: observed nonzero, observed with unreadable amount, evidence-backed explicit zero, not observed with null, uncertain, contradictory states, line/document discounts, service charge, tip, other fees, inclusive/exclusive/none/uncertain tax, both LLM passes missing an OCR adjustment indicator, and prohibited auto-approval. Keep exact evidence requirements and no mathematical fabrication.
- Preflight 200-case target (60 real; 170 provisional prepared); freeze balanced reduced external sample only with owner approval if budget requires. Compare B1/B2/B3 on identical cases and report actual sample sizes, coverage and uncertainty.

- Phase 03: compare readable vs unusable input on dev, including severe blur, low resolution/contrast, ordinary unfamiliar layouts, clipped but readable receipts and non-receipts. Assert unusable input makes no paid extraction; measure false rejects/missed unusable inputs and bounded retry. Phase 04: test reference-driven currency codes/minor units (including 0/3 places), unknown/mixed currency and ambiguous separators, missing required vs optional fields, contextual synonyms and conflicting total labels with exact source evidence. No keyword-only rejection.

## Phase 09 review refinement acceptance (pending)

- Synthetic source evidence fixtures: matching attempt/page/line and coordinates, absent/invalid/foreign coordinates, exact fallback span or unavailable state; printed/calculated discrepancy remains visible and distinct from original extracted values.
- Synthetic review queue: deterministic documented severity and reason/status/priority filters, uncategorized reasons visible, unfiltered queue restored, stable oldest-first ordering and no change to route or approval state.
- Persisted timeline fixtures: recorded intake through outcome, bounded recovery/actual attempts, stable time/ID order, restart/replay without duplicate logical events, missing history explicitly labeled, independent delivery vs approval and system failure.
- Auth/privacy and cost checks: unauthorized evidence/list/detail access denied; no raw evidence in errors, logs, traces, Sheets or emails; no extra model calls/tools/workflows. Exercise upload quality and review guards as before. These are planned tests, not measured results.

Phase 03 local verification complete: both real OCR smokes and matched dev runs, conservative quality screening, selected model fingerprints, one optional resize attempt, retention of original evidence and typed engine failure contract. Live duplicate fixture recovers total evidence on resize (still review-only); hard-screen fixtures make no OCR attempts. See the Phase 03 report. Graph-level timeouts/restart/recovery and safe PDF upload remain pending; local experiments are not held-out approval accuracy.

Phase 04 local contract tests cover Pydantic malformed/extra fields and canonical Decimal strings, ISO XML fingerprint mismatch and reference handling, ambiguous dates/amounts, dynamic contextual labels and source-role disambiguation, exact OCR spans and attempt identity, omitted monetary rows, missing mandatory/optional fields, explicit zero versus unknown tax/adjustments, discrepancies, mixed currencies and independent agreement. Routine CI uses fictional currency fixtures. Phase 04 final local checks do not include a live independent LLM, database vendor/duplicate queries, graph routing or hosted CI (awaiting push).
