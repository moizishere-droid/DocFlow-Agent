# Phase 04 - Schemas and Deterministic Validation

**Status: Complete locally (24 Dec 2026).** Hosted CI for these changes awaits review/commit/push; Phase 05 not started.

| Decision | Why | Trade-off / limitation |
|---|---|---|
| One canonical Pydantic 2.14.4 schema; context-aware input labels | Consistent JSON/DB contract while item/product/material, seller/vendor/merchant, VAT/GST etc. map to equivalent roles | Contextual rules are not a general semantic model; full LLM-based extraction later |
| Decimal strings and typed ISO dates; explicit nullable keys | Avoid binary float drift, fabricated values and ambiguous types | Require unambiguous printed date/amount format or review |
| Pin official SIX ISO 4217 List One (2026-09-17) with SHA-256 | Dynamic code/minor unit lookup rather than a small hardcoded currency list | No automatic currency conversion, fund/historical/ambiguous currency review; 155 numeric minor-unit codes do not prove 155 tested layouts |
| Exact source evidence and label context | Verify each claimed value against retained OCR attempt/page/line/offset; disallow reused and partial numbers | Strict leading or immediately preceding standalone label plus value; complex/unrecognized tables need later semantic work/review |
| Mandatory adjustment states, explicit zero and tax treatment | Detect omitted discounts, tips, service charges, fees and tax inclusion | Nonzero/uncertain adjustments, inclusive taxes and settlement ambiguity block automatic approval; do not implement unsupported accounting |
| Arithmetic diagnostics and typed check outcomes | Exact item sum and subtotal+tax, quantity×unit price when present, date plausibility; recoverable defects classified | Zero sum tolerance, HALF_UP product rounding are provisional conservative dev decisions. No rewriting source totals |
| Separate independent agreement check | A second candidate must agree on required header fields and adjustment states; never replace evidence checks | Actual independent LLM calls, DB vendor/duplicate logic, routing and authorization later |

## Evidence

On authored development examples, exact label rules handled 10/32 and contextual labels 32/32; reference-driven number examples 10/10; 7/7 designed valid local candidates passed and 21/21 designed defective candidates blocked, with intended blocker detected. The matched live 36-image dev probe found international total label hints improved 0/10 to 6/10 after recognizing standalone labels; Pakistani remained 10/10. It measures hint visibility, not extracted amount correctness. All 86 tests pass, no paid calls, no AWS resources and no held-out usage. See [detailed report](../reports/04_schemas_and_validation.md), [executed notebook](../../notebooks/04_schemas_and_validation.ipynb) and generated `eval/results/phase04/summary.md`.

## Next

Phase 05 implements the rule-based B1 extraction/evaluation baseline using the same selected OCR and typed source contract. Do not claim a local validation result is an approval; vendor lookup, duplicates, graph and human review remain pending. Privacy/licensing and holdout/cost gates unchanged.
