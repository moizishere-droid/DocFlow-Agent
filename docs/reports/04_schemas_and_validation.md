# Phase 04 - Schemas and Deterministic Validation

**Status: Complete in local development scope (24 Dec 2026).** Phase 05 not started. Hosted Phase 04 CI is pending commit/push. No live LLM, AWS provisioning, held-out search or currency conversion.

## 1. Research and decisions

Reviewed [Pydantic validators](https://docs.pydantic.dev/latest/concepts/validators/), [Pydantic configuration](https://docs.pydantic.dev/latest/api/config/) and the [official SIX ISO 4217 maintenance source](https://www.six-group.com/en/products-services/financial-information/market-reference-data/data-standards.html). Pydantic 2.14.4 is the verified installed version and now a pinned application core dependency (not a new model). Use the schema contract in `app/core/receipt_schema.py` rather than free-form LLM JSON or layout-dependent types. `extra=forbid` rejects unexpected instructions/approval fields; decimal strings, dates, strict bounded evidence offsets and finite nonnegative values are validated. Optional nulls explicitly represent absence. Required keys are always present (possibly null); local validation distinguishes mandatory missing evidence from absent optional address or absent optional quantity/price. Report visibly omitted recognized item, quantity and price rows rather than silently ignoring them.

The owner downloaded official List One XML locally on 24 Dec 2026; its internal publication date and SHA-256 are pinned in `app/core/currency_reference.json`. The loader verifies exact bytes and publication, parses each code dynamically from the XML, rejects funds (`IsFund=true`) and entries lacking supported numeric minor units, and never falls back to invented codes or automatic downloads. The raw XML remains in ignored `data/reference/list-one.xml`; no redistribution claim. Data availability is not equivalent to OCR coverage or supported accounting. Explicit printed code (or unambiguously supported euro symbol) is required; ambiguous bare currency symbols, historical/unassigned/non-monetary codes and competing currencies do not pass. No currency conversion. Use native Decimal; supported number grammar accepts decimal dot/comma and valid three-digit grouping with comma/dot/space/apostrophe. When multiple interpretations exist, e.g. 25.000, require reliable printed format context; never choose the one that fits a wanted total or reference locale. Locale markers are limited and explicit; unsupported conventions stay review. Date parser accepts ISO and unambiguous supported four-digit separated dates; a date such as 01/02/2026 needs a printed ordering cue. Date plausibility uses explicit caller reference date (experiment 2026-12-24) and provisional lower bound 1900-01-01; no future dates. Historical currency validity is not reconstructed.

The input vocabulary can vary while canonical schema is fixed. `field_mapping.py` is a deliberately finite contextual alias/label classifier, not an embedding or general semantic model. It differentiates item/product/material/description, vendor/seller/merchant, tax/VAT/GST, line versus gross total, discount/fee/tip and ambiguous settlement. First compare authored exact matching to contextual matching; then probe selected PaddleOCR on existing golden dev and controlled dev. The first real run showed international total cues could be split across separate OCR lines. Recognize standalone labels and only permit evidence from the immediately following unambiguous value line (or same line leading label). A nonadjacent value, unrelated label, competing monetary row or unresolved settlement/adjustment blocks passing. Full LLM semantic extraction is planned in later phases, with the same validation contract. Unknown labels are not inherently invalid receipts; their semantics remain unresolved. Complex item tables, unsupported OCR reading sequences, natural language synonyms outside the examples and other scripts may need human review.

## 2. Implementation contract

| File | Responsibility |
|---|---|
| `app/core/receipt_schema.py` | Typed immutable-style extraction models, nullable fields, required adjustment/tax statuses, per-field literal source references and provenance |
| `app/core/currency.py` | Verify pinned ISO snapshot, parse currency precision, conservative ambiguous number/date interpretation |
| `app/core/currency_reference.json` | Official source URL, publication/retrieval dates, fingerprint and counts (not the source data) |
| `app/core/field_mapping.py` | Contextual known-label hints, explicit locale clues and independent adjustment/tax indicators |
| `app/core/validation.py` | Trusted OCR source matching, amount/context and association checks, typed pass/fail/indeterminate reports, arithmetic/date and independent-candidate comparison |
| `eval/phase04_fixtures.py` | Fictional authored development-only candidate/evidence and corruption cases |
| `eval/phase04_experiment.py` | Run three local comparative fixture experiments against actual pinned registry |
| `eval/phase04_ocr_probe.py` | Reuse matched golden/controlled development images with selected original-image PaddleOCR and quality screen, report only visible hints |
| `eval/make_report.py --validation` | Generate aggregate results from saved local evidence |
| `tests/unit/test_receipt_validation.py` | Deterministic malformed schema, currency fingerprint, normalization, validation, source-span and comparison regressions |
| `notebooks/04_schemas_and_validation.ipynb` | Executed research and measured results (seven code cells) |

**Evidence:** Every claimed non-null value needs an exact attempt/page/line ID and text span, and leading/adjacent role evidence for financial rows. OCR spans use Python character offsets into retained lines; never fabricate coordinates. Only trusted retained OCR text enters validation; a candidate-provided text/string alone is not proof. Reject wrong-attempt, partial numeric, reused, unexpected or duplicate evidence; fail or return indeterminate for mismatched values/context. Preserve printed amounts and report signed calculated discrepancy separately. Source role/association is intentionally conservative; line-item rows must be distinct and nearby before intervening summary/item rows. Exact spans are necessary, not sufficient, for semantic correctness. Later graph supplies trusted provenance/attempt context and checks distinct actual LLM passes; source text is untrusted data.

**Financial policy:** Supported initial local format is tax-exclusive or explicit no-tax only. Check item amounts sum to subtotal and subtotal + tax equals total exactly (zero tolerance, avoid silent approval of one-minor-unit errors); if both quantity and unit price are printed, multiply and quantize to currency minor units with ROUND_HALF_UP. No guessing, no automatic corrections and no unauthorized tolerance change. Explicit no-tax statement or printed tax zero is distinguishable from missing tax. Required `MonetaryAdjustment` states distinguish not observed (null), explicit zero (literal), present (positive or unreadable), uncertain; document versus line discount, service charge, tip, other fee retained. Independent scanner blocks unresolved adjustment indicators, conflicting tax or competing summary values and unclaimed visible numeric rows. Nonzero/uncertain adjustments and inclusive/unsupported tax semantics cannot pass the initial policy; calculations are not generalized to tax-inclusive or discounted receipts. Independent candidate agreement is a separate check on vendor/date/currency/total/tax treatment/adjustment states and aligned line discounts, never proof of truth. No final authorization: DB vendor lookup, distinct duplicate query, actual extraction/recovery, human decision and persistence/API integration await their corresponding phases.

## 3. Executed measurements

The generated summary below is produced by `eval/make_report.py --validation` from actual `validation.json`, `ocr_hint_probe_before.json` and `ocr_hint_probe.json` in `eval/results/phase04`. Fixture candidates are explicitly authored, not LLM predictions. Probe is a repeated matched run using existing 10 PK + 10 international golden and 16 controlled dev images; original input/quality gate only, no OCR retry. Three physical-screen rejects are counted in submitted denominators. No transcript, raw receipt or test data copied to the public repo.

### Generated development-only validation research

These are authored deterministic tests, not model extraction or approval accuracy.

- SIX ISO reference publication: 2026-09-17; SHA-256: `33139b438657d1cee116ba737807ea71d19d6de4b90f799a09c56f0cc6a1b0ff`.
- Distinct ISO codes: 178; entries with supported numeric minor units: 155 (not a claim of tested receipt layouts).
- Date reference: 2026-12-24.

| Experiment | Result |
|---|---:|
| Exact matching (incl. correct unknown abstentions) | 10/32 |
| Contextual label matching (same authored examples) | 32/32 |
| Reference-driven number examples | 10/10 |
| Expected local-check passes | 7/7 |
| Expected blocked cases | 21/21 |
| Designed failure check detected | 21/21 |

| Fictional dev scenario | Expected local pass | Observed local pass | Intended blocker |
|---|---|---|---|
| clean | True | True | N/A |
| synonym | True | True | N/A |
| zero_minor_units | True | True | N/A |
| three_minor_units | True | True | N/A |
| comma_decimal | True | True | N/A |
| explicit_no_tax | True | True | N/A |
| explicit_zero_discount | True | True | N/A |
| incorrect_total | False | False | total_sum |
| invented_total | False | False | unsupported_value |
| incorrect_quantity_product | False | False | quantity_times_unit_price |
| missing_tax | False | False | missing_required_field |
| missing_date | False | False | date_missing |
| missing_total_evidence | False | False | missing_evidence |
| hidden_discount | False | False | unresolved_adjustment_indicator |
| hidden_tip | False | False | unresolved_adjustment_indicator |
| hidden_service_charge | False | False | unresolved_adjustment_indicator |
| inclusive_tax | False | False | unsupported_tax_treatment |
| visible_discount | False | False | unsupported_adjustment |
| ambiguous_total_label | False | False | ambiguous_field_context |
| competing_totals | False | False | competing_total_or_settlement |
| mixed_currencies | False | False | mixed_or_unknown_currency |
| unknown_currency | False | False | unknown_currency |
| ambiguous_separator | False | False | ambiguous_amount |
| ambiguous_date | False | False | ambiguous_date |
| future_date | False | False | date_plausibility |
| conflicting_tax | False | False | conflicting_tax_treatment |
| unfamiliar_label | False | False | ambiguous_item_context |
| partial_number | False | False | unsupported_value |

## Live selected-OCR hint coverage

20 golden primary + 16 controlled dev; document-level visible label hint coverage only; no extracted candidate, no accuracy or approval rate

| Cohort | Submitted | Screened | Nonempty OCR | Gross total hint | Tax hint | Subtotal hint |
|---|---:|---:|---:|---:|---:|---:|
| controlled | 16 | 3 | 13 | 6 | 10 | 11 |
| intl | 10 | 0 | 10 | 6 | 4 | 2 |
| pk | 10 | 0 | 10 | 10 | 10 | 9 |

Same development subset before/after recognizing standalone labels (hint coverage, not field accuracy):

| Cohort | Gross total hint before → after | Tax hint before → after | Subtotal hint before → after |
|---|---:|---:|---:|
| controlled | 6 → 6 | 10 → 10 | 11 → 11 |
| intl | 0 → 6 | 4 → 4 | 0 → 2 |
| pk | 10 → 10 | 10 → 10 | 9 → 9 |

Local checks do not authorize approval. Vendor lookup, duplicate check, independent extraction, human review and graph/API integration are separate phases.
Paid calls: 0; AWS resources created: 0; held-out used: False.

## 4. Interpretation and limitations

- Authored cases are intentionally designed around known requirements, so 32/32 mapping and 21/21 corruptions caught must not be generalized to novel receipts. Actual OCR hint counts demonstrate gaps (international gross total hints 6/10 and subtotal hints 2/10 after the change); not an extraction or approval score. A label hint alone does not prove its value association. The conservative scanner may create false reviews, which needs measurement in later B1/B3 dev evaluation; no loosened policy based on desired coverage.
- Explicit locale detection is intentionally limited; unknown, ambiguous and mixed formats require review. Unusual grouping, dates without an evidenced order, multiple-column table layouts, absent printed tax treatment and novel semantic phrases may require review. The reference gives minor units, not currency detection or international OCR accuracy.
- Local validation is intentionally insufficient for approval. Phase 05 B1 baseline, Phase 06 real MCP tools, Phase 07 graph/LLM integration and actual independent passes, Phase 08 persistence/duplicate checks and Phase 09 API/human review remain pending. No SROIE/CORD use or frozen test selection. Six-dollar API and annual AWS credit constraints unchanged.

## 5. Reproduction and acceptance

Use verified local `data/reference/list-one.xml` (exact SHA from `app/core/currency_reference.json`), previously downloaded Phase 03 weights and approved local datasets. For a clean machine, `python -m pip install -e ".[dev,quality]"` installs Pydantic and CI dependencies; OCR/dataset extras as in Phase 03. Routine CI uses a small explicitly fictional reference and mock evidence only, so no official XML or pretrained models are required by tests.

```powershell
.\.venv\Scripts\python.exe -m eval.phase04_experiment
.\.venv\Scripts\python.exe -m eval.phase04_ocr_probe
.\.venv\Scripts\python.exe eval/make_report.py --validation
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe -m pip check
```

Local verification: 86 tests passed, Ruff lint/format passed, pip check found no broken requirements. The repeated probe used stored baseline results from its prior implementation; running the final probe command now reproduces the final matcher rather than the earlier ablation.

- [x] Typed Pydantic contract, adjustment states and exact evidence references.
- [x] Actual official hash-pinned ISO data and deterministic normalization tests.
- [x] Contextual mapping, missing fields, source checks, typed arithmetic/date failures and agreement check.
- [x] Authored experiments and matched real development OCR hint probe; executed notebook and docs.
- [x] Local tests and lint pass; no paid calls or test-set inspection.
- [ ] Hosted CI for this change after owner review and push (previous Phase 03 run green).

Phase 04 is complete locally; Phase 05 awaits owner approval.
