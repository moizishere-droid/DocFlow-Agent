# Phase 02 — Dataset preparation, quality assurance and evaluation design

**Date:** 22 December 2026; revised 23 December 2026 (owner-approved expansion). **Milestone:** 1. **Status:** Phase 02 local development preparation completed and verified; final held-out selection deferred by owner to later evaluation readiness. No OCR/LLM baseline, paid call, AWS provisioning, or held-out output run. This is not a full Milestone 1 pass.

## Source audit and rights

| Source | Declared terms and disposition |
|---|---|
| [Pakistani synthetic](https://www.kaggle.com/datasets/rubabq66/receipt-dataset) | Source displayed CC0; synthetic PKR-only, same visual template. Local source pinned. Do not assume every third-party element is independently cleared for redistribution. |
| [International synthetic](https://huggingface.co/datasets/albertobarnabo/synthetic-receipts-ocr) | Publisher declares Apache-2.0; official train/eval boundary retained; locally pinned one train shard and both eval shards. No raw data committed. |
| [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), [creator](https://github.com/clovaai/cord) | Declared CC BY 4.0 (retain attribution). Previously matched published SHA-256. Real receipt images are on external-processing hold pending complete local privacy review. |
| [SROIE mirror](https://huggingface.co/datasets/jsdnrs/ICDAR2019-SROIE) and [NOTICE](https://huggingface.co/datasets/jsdnrs/ICDAR2019-SROIE/blob/main/NOTICE) | Mirror declares CC BY 4.0 and attributes Huang et al. The [original organizer terms](https://rrc.cvc.uab.es/?ch=13&com=downloads) remained inaccessible on recheck. Owner confirmed quarantine; no SROIE selection or external processing. Mirror additional annotations, duplicates/conflicting labels, and transcript truncation require handling if cleared later. |
| Controlled fixtures | Authored fictional transactions; not representative genuine invoices/receipts. |

The first local audit decoded the images and checked annotation schemas/arithmetic. The reproducible Phase 02 script rechecks all six file hashes before reading, and screens synthetic base documents for overlap. Source fingerprints are locally captured, not all independently upstream-verified; CORD had an upstream match. No downloads are automated or needed. The six unchanged source files were copied into `data/raw/`, verified against their pinned hashes, and the original Downloads files remain as backups. Both `data/raw/` and `data/prepared/` are ignored by Git. See generated evidence below. Risk indicators in OCR labels do not prove an image has no private data; source licenses, privacy and hosted processing permissions are separate.

## Experimental protocol and results

Research: [executed notebook](../../notebooks/02_dataset_preparation.ipynb). This contains 10 executed code cells with retained, aggregate-only outputs, covering verification, source schema/counts, split isolation, actual development labels/images, reference arithmetic, vendor coverage, leakage demonstration/aggregate results, controlled dev fixtures and evidence export. Generated aggregate output: `eval/results/phase02_audit.json` and `eval/results/phase02_audit.md`, via `eval/make_report.py --audit`. These are local ignored artifacts, not OCR/LLM metrics. The notebook also saves `eval/results/phase02_notebook_checks.json`; `make_report.py --audit` includes it only when its dev manifest hash matches.

- Python 3.11 system interpreter tested with pyarrow 23.0.1 and Pillow 13.0.0; optional `datasets` extra pins these direct versions. Installation into the project .venv remains unverified. No transitive lock claimed.
- Namespaced base IDs, deterministic SHA-256 ranking with seed `docflow-phase02-v1`, round robin over source category/locale; choose international photo representation for both dev and provisional comparison. Clean/photo siblings never split. Previously inspected Pakistani IDs 1-31 reserved audit only; their vendor groups are development-side. Pakistan candidate vendor groups disjoint from dev; same fixed source template remains a limitation.
- Partition registry-seed records independently by ID hash before sampling dev. Build normalized exact-name registry only from these and predeclared fictional vendors. Do not use held-out names for enrollment/selection by potential approval.
- Compare source-base IDs, image byte hashes (including both international siblings), whitespace-normalized transcriptions and perceptual 128-bit difference hash (Hamming <=5) plus character-trigram Jaccard >=0.90 and length ratio >=0.90. Heuristic screen not proof of no near duplicates or shared template. Screen all eligible synthetic candidate pools against selected development, audit and seed documents, plus seed versus dev. No exact or heuristic matches surfaced in these comparisons in generated report; no international font overlap. Pakistan vendor groups separated but not layout-independent. Reference labels used only for grouping/scoring and dev label coverage, not model input.

| Measure (generated audit) | Observed |
|---|---:|
| Primary dev | 100 (50 Pakistan; 50 international) |
| Golden subset | 20 (10 + 10; original 10 retained) |
| Independent synthetic registry seed base records | 609 |
| Registry normalized names including fictional vendors | 336 |
| Pakistani dev reference vendor coverage | 50/50 (100%) |
| International dev reference vendor coverage | 16/50 (32%); 34 unknown |
| International dev tax-inclusive | 40/50 |
| Pakistani development-side / candidate vendor groups | 23 / 11 |
| Provisional primary candidate IDs | 100 (50 + 50) |
| Provisional CORD candidate IDs | 30, blocked for external processing |
| SROIE selected | 0; planned 30 quarantined |
| Controlled dev / holdout | 16 / 40; 16 scripted expected positives |
| Total provisional prepared / target | 170 / 200; none frozen |

### Executed notebook cross-checks (development only)

| Experiment | Observed result |
|---|---|
| Copied raw files, verified exact source hashes | 6/6; 941,805,926 bytes |
| Selected primary dev image decoding and uniqueness | 100/100 valid and distinct hashes |
| Pakistan dev category sample | 10 receipts in each of 5 categories |
| International dev locale sample | 10 receipts in each of 5 locales |
| Pakistan subtotal and total reference checks | 50/50 consistent |
| Pakistan dev item quantity > 1 | 96/244 lines require checking whether unit price is actually printed |
| International tax-inclusive reference checks | 40/40 consistent; subtotal intentionally absent |
| International tax-exclusive reference checks | 10/10 consistent |
| Independent registry rebuilt and compared | 336 normalized names; matches persisted registry |
| Controlled development images | 16/16 verified |
| ID isolation and golden subset | Passed; no test freeze |

These are executed notebook checks, not OCR accuracy or agent decisions. The original 40-dev/10-golden evidence is archived under ignored `eval/results/phase02_previous/`; original 40 dev and 10 golden IDs are retained in the expanded sets, verified in the notebook. The expanded audit and dev-only cross-check are current. The notebook does not expose raw receipt images, private candidate IDs, held-out label values or reference text. The toy exact/near duplicate example illustrates the real reusable function; the reported full-pool overlap counts come from the actual saved audit, not a toy experiment.

Aggregate CORD triage screened text for email-like strings and contiguous 10+ digits; two documents flagged by that narrower detector, excluded before candidate selection. The previous broader audit used other digit patterns; counts are not directly comparable. Manual image privacy review remains required, including possible names, addresses, card/phone/order/tax IDs and untranscribed text. Select and record privacy-only exclusions before any model outputs; do not upload unreviewed images or OCR text to hosted services, trace, Git, S3 or logs. Local review must document each candidate's disposition; any redacted derivative needs independent integrity/provenance, field eligibility and hash checks. No clearance is silently inferred from absence of regex hits.

Registry label coverage is neither actual OCR matching precision nor approval coverage. The conservative international reference result and tax inclusion explain why real natural auto-approval may be sparse; known-vendor controlled positives deliberately exercise it. Do not relax approval or enroll holdout vendors.

## Reference and controlled policy

`eval/datasets/scoring_policy.json` records cohort-specific labeled fields and scoring limitations. Pakistan unit prices not explicitly printed are excluded from extraction scoring; missing labels are N/A, not negative labels. CORD uses both observed grouping styles; parse only with evidence, never to force a total. International tax-inclusive prices do not add tax twice; absent subtotal is not hallucinated. Multiple currency codes retain original currency and decimal precision; JPY zero, PKR two, KWD three are fixture examples only. Phase 04 will derive valid codes and minor units from a dated, hash-pinned [SIX ISO 4217 reference](https://www.six-group.com/en/products-services/financial-information/market-reference-data/data-standards.html); no hardcoded allowlist and no conversion. Unknown, mixed, historical/unsupported or ambiguous currency/locale routes to review, never inferred from a desired total. Runtime full approval policy remains strict; executable schemas/normalizers are Phase 04 work.

Control generator predeclares 40 held-out authored scenarios and 16 separate dev examples. Sixteen clean positives span PKR, USD, GBP, EUR, CAD, KWD, IDR, MYR, JPY, CLP, VND, CHF, BHD, OMR, TND and AUD, with contextual label variants and explicit locale/number-format examples. Original 20 cases retained; new cases add severe blur, tiny resolution, low contrast, legible non-receipt, readable crop, missing vendor/total, minimal evidence, unknown and mixed currencies, ambiguous numeric separators and conflicting total labels. Unreadable/unsupported cases have no scoreable monetary reference; readable incomplete cases have null missing fields and review expectations. Positive fixture arithmetic uses Decimal and appropriate 0/2/3-place rounding. These are authored expected outcomes, not measured router decisions. All 55 PNGs decoded and one PDF header verified (full PDF parser/page/render verification pending); no exact-byte duplicate across controlled partitions. Original separate dev and three held-out layout variants retained. Authored fixtures are white-box safety tests, not independent field evidence. Technical timeout/invalid response/exhausted repair are later mocked workflow tests.

### Approved improvements to implement in later checkpoints

| Requirement | Implementation and verification |
|---|---|
| Local intake quality gate | Phase 03: calibrate resolution/blur/contrast/exposure signals on dev with degraded and clean cases. Clearly unusable inputs request re-upload before OCR/paid extraction; borderline uses local OCR and at most one allowed alternate OCR/preprocessing retry. No fixed universal blur threshold or format-based rejection. Measure false rejects, missed unusable inputs, retries and latency. |
| Missing evidence | Phase 04/07: optional absent fields return null; readable missing required evidence needs human review; widespread unusable OCR evidence needs a clearer upload before paid extraction. A high null count alone is not proof of blur or a bad receipt. |
| International currency/format | Phase 04: versioned source-based currency/minor-unit reference, locale-aware Decimal parsing, exact printed evidence; preserve original currency. Unknown/ambiguous/mixed or unsupported evidence cannot auto-approve. Only verified OCR languages/layouts supported. |
| Contextual terminology | Phase 04/07/11: use canonical schema for item/product/material/description, vendor/merchant/seller, VAT/GST/tax etc. Preserve exact OCR spans and semantic roles; amount due vs gross total may differ. No blind keyword acceptance or inferred amount. |
| Safe API response | Phase 09 integrates local gate, gives actionable re-upload reason and distinct system failure status; no new MCP tools/workflows. |

### Budget control (planning, not a cost estimate)

The full 200-case comparison allows at most 1 B2 + 4 B3 extraction calls per case = 1,000 paid calls before gates/rejections, not an authorized run. Keep the existing $0.60 pilot, $1.40 dev, $3.40 final evaluation and $0.60 contingency allocations within $6 total. Local OCR on all 100 dev plus separate controlled dev is free of LLM charges. Paid dev uses a predeclared budgeted subset after measured tokens/prices and owner approval. Preflight before freeze, propose a reduced/revised cohort only with owner approval and retain controlled safety checks. $100 annual AWS credit unchanged, no provisioning without separate approval. 170 provisional prepared includes 30 CORD privacy-blocked candidates; SROIE 30 is not selected. Zero paid calls; no OCR/agent evaluation run.

## Reproduction and local artifacts

Run from repository root:

```powershell
py -3.11 eval/datasets/download.py --source-dir data/raw
py -3.11 eval/datasets/create_splits.py --source-dir data/raw
py -3.11 eval/make_report.py --audit
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe -m pytest -q
```

Use `pip install -e ".[dev,datasets]"` in the venv for the pinned optional dependencies when package access is available. The source verifier fails on mismatch. `create_splits.py` refuses to overwrite a nonempty frozen test manifest. `data/splits/dev_ids.txt`, `golden_ids.txt`, and `vendor_master.csv` contain metadata only. Dev and registry/audit/candidate ID intersections checked; golden is a subset of dev. `data/prepared/dev_manifest.json` records representation and registry provenance; `candidate_manifest.json` is explicitly provisional. Controlled dev and holdout images and label JSON files use separate ignored paths. No raw data committed. Test IDs remain empty intentionally. A full repeat run reproduced all five manifest file SHA-256 fingerprints exactly (dev IDs, golden IDs, vendor master, private dev manifest and provisional candidate manifest).

## Phase 02 completion checklist (completed local scope)

- [x] Verified all six pinned local source files in `data/raw/`.
- [x] Independent registry seed, development IDs, golden subset and leakage screening.
- [x] Provisional cohort and controlled case plan, authored fixtures and scoring contract.
- [x] Executed explanatory notebook with recorded outputs and aggregate report.
- [x] Deterministic tests (11 total passed, including eight Phase 02 tests), Ruff lint/format.

## Deferred prerequisites for final held-out evaluation (not failed Phase 02 tests)

| Prerequisite | Why it cannot be marked passed yet | Required before |
|---|---|---|
| CORD local image privacy clearance | Released annotations omit some text and automated screening cannot certify that all images are free of sensitive content. Inspect locally, record dispositions and never upload unreviewed images. | Any externally processed CORD evaluation |
| SROIE original license and privacy clearance | Mirror license is declared but original organizer terms were unreachable. Owner explicitly chose quarantine; no SROIE selection or hosted use. An alternative or cohort revision requires explicit approval. | Any SROIE use, and final held-out selection |
| Evaluation cost preflight and final test freeze | Actual selected OCR/LLM token use and cost estimates are not available yet. Lock cohort IDs and configuration only after legal/privacy and approved cost gates. | Phase 11 held-out execution |
| Optional dataset dependencies in project venv | Notebook and preparation ran under system Python 3.11 with pinned pyarrow/Pillow. Isolated installation is not yet verified. | Reproducing the experiments using the project venv |

## Later implementation phases (not Phase 02 tasks)

| Phase | Upcoming work |
|---|---|
| 03 | Matched OCR engine comparison on enlarged dev; quality screening and image/PDF handling checks |
| 04 | Adjustment-aware schema, reference-driven currency/locale normalization, semantic evidence mapping, deterministic validators |
| 05 | B1 dev baseline and saved output |
| 11 | Actual OCR/model candidate/vendor resolution and eligibility funnel; budget-approved evaluation; frozen held-out comparison |

**Phase 02 local preparation is complete under the owner's approved deferral.** The safeguards above remain mandatory before their corresponding evaluation/use; they have not been failed or waived. No paid API/cloud action authorized. This is not a completed accuracy benchmark.
