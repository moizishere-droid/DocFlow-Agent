# Evaluation and reproducibility

**Status:** Pre-registered evaluation design from [proposal](../docflow-agent-proposal.md), Sections 6.1, 8, 9 and 11. Offline dataset preparation and dev-only OCR/validation research are implemented; dev/golden manifests populated, held-out selection provisional, no LLM/held-out evaluation results. SROIE quarantined by owner decision; CORD external use requires privacy clearance. See [Phase 02 report](reports/02_dataset_preparation.md).

## Data governance and split policy

- Use 50 Pakistani synthetic dev and 50 provisional Pakistani held-out receipts from [Pakistani Receipt Dataset](https://www.kaggle.com/datasets/rubabq66/receipt-dataset). Protect previously inspected IDs, separate vendor groups, and report the shared template limitation; unprinted unit-price labels are masked. Use [Synthetic Receipts OCR](https://huggingface.co/datasets/albertobarnabo/synthetic-receipts-ocr) for primary full-field evaluation (vendor, date, currency, item amounts, subtotal, tax and total). Verify dataset license/terms, field mapping, label completeness, source revision and group identity before download/freeze. Use official train only for dev, official evaluation only for primary test; choose one image variant per base receipt and keep clean/degraded siblings together. Do not train a model.
- Use [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) official test as a separate real-receipt external check, scoring only supported labels. CORD does not reliably establish vendor/date correctness or approval safety. Do not use CORD or SROIE for tuning. Separately hold out controlled synthetic known-vendor, duplicate, corrupt, injection and other scenario documents, with a predeclared fictional vendor registry and scenario expectations independent of test labels. Do not pool these cohorts or claim real-world invoice generalization.
- Add [SROIE](https://huggingface.co/datasets/jsdnrs/ICDAR2019-SROIE) as a separate external header-only check: company, date, address and total; verify original Task 3 test membership and terms. No tax or item scoring; neither real-receipt cohort establishes full-policy safety.
- Create and freeze `data/splits/dev_ids.txt`, `test_ids.txt` and `golden_ids.txt` with cohort metadata. Planning defaults: 100 primary dev documents (50 Pakistan + 50 international), 20 golden drawn from dev, 100 primary test (50 + 50) (minimum 50), 30 CORD external test, 30 SROIE external target (quarantined; defer final selection), 40 controlled held-out scenarios. Total target: 200 held-out cases including 60 real public receipts; 170 provisional candidates prepared and none frozen. Compare all three systems on the same predeclared cases; at one B2 and up to four B3 calls per case, the maximum is 1000 paid calls, not a measured charge. If the $3.40 frozen allocation and whole $6 cap cannot support this after dev preflight, propose balanced 20+20 external fallback before freeze (180 total at full primary/controlled targets); preserve primary minimum 50 and 40 controlled cases. Further changes require approval before seeing test outputs. Confirm feasibility before freeze; prevent base-document overlap and label leakage. Keep development fixtures separate from controlled holdout.
- Tune OCR selection, prompts, routing thresholds and check tolerances on dev only. Golden is for cached CI regression; never tune against or inspect frozen test outputs to make adjustments.
- Keep raw data outside Git. Version permitted IDs, manifests, synthetic vendor master and pipeline metadata. Use licensed public/synthetic data only and private artifact storage where permitted.

## Systems compared

| System | Extraction and approval behavior |
|---|---|
| B1 | OCR with regex/heuristics; returned extractions treated as auto-approved for offline comparison; missing candidates counted separately |
| B2 | Same initial OCR/input; single-pass selected LLM, no validation; auto-approve returned extractions for offline comparison |
| B3 | Same initial OCR and selected LLM; independently extract twice, link source evidence, diagnose failures, select bounded recovery, validate through typed MCP tools and route to approval or review |

For B3, record the final machine candidate before review separately from human-assisted output. Same initial OCR/input for all systems, with alternate OCR allowed only as B3's measured recovery action. Use the same selected dev-pilot LLM for B2/B3, same scoring and reference date, and isolated/reset duplicate and vendor state with the same predeclared fixtures. Freeze configuration, vendor registry and execution order before the test. Baseline "approval" is simulated, not a production authorization. Evaluate any developer scenarios on dev first; hold out distinct controlled scenarios.

## Metrics and interpretation

| Metric | Definition / reporting requirement |
|---|---|
| Field accuracy | Correct normalized values divided by scoreable labeled fields (report per field; document normalization and amount tolerance) |
| Line-item accuracy | Matched items / labeled items on each cohort where labels support scoring; document matching rules |
| Document exact match | All required benchmark key fields correct / all submitted documents with scoreable required labels; missing candidates count as incorrect; additionally report candidate-only match |
| Silent error rate | Incorrect auto-approved documents / auto-approved documents with enough ground truth to score correctness; numerator, denominator and scoreable count; N/A if denominator zero |
| Vendor coverage | Unambiguous known vendors among scoreable reference labels; actual valid candidate matches over all submitted; audit false matches, ambiguous/missing counts and ineligible reasons separately |
| Adjustment detection | Recall and false positives by adjustment/status on labeled controlled cases, verified source spans, unsupported-tax/adjustment route accuracy; unannotated datasets N/A |
| Auto-approval coverage | Auto-approved documents / all submitted documents; interpret together with silent errors |
| Escalation quality | Precision and recall of human-review routing versus correctness of scoreable final machine candidates before review; report escalation coverage over all submitted documents and missing/unreadable separately |
| Validator detection recall | Detected injected corruptions / eligible injected corruptions; report construction and cases |
| Trajectory correctness | Cases satisfying expected allowed route/tool-call assertions and no forbidden actions / eligible scenario cases; report by case, including exhausted recovery |
| Recovery utility | Eligible recoveries that correct the targeted defect with retained evidence; report counts and additional calls/cost/latency; no causal claim without a controlled comparison |
| Cost and latency | Per-document tokens, provider cost, p50/p95 latency; specify run and timing boundary |
| Robustness | Prompt-injection and low-quality scan behavior; report separately from held-out receipt benchmark |

Exact scoring rules, key fields, amount tolerance, missing-value semantics and golden threshold must be frozen with config before test. Human-assisted accuracy is a separate result. Reduced silent errors at lower auto-approval coverage is a trade-off, not proof of universally improved extraction.

## Evidence (Weeks 1-2) and DVC (later hardening)

Milestone 1: deterministic scripts, pinned manifests, saved B1 dev results and replay instructions. Later hardening: create a DVC pipeline for dataset preparation, split validation, B1 dev evaluation and report generation. Version pipeline/lock metadata; keep raw data, cached responses and other restricted artifacts outside Git. Reuse the approved evaluation commands. The clean-checkout reproduction must use the same revision, split, code and inputs and produce the same B1 dev report. Fresh live LLM calls are separate from exact cached replay. Record permitted data artifact locations and access instructions once verified.

## Execution protocol (target commands)

```bash
python eval/run_eval.py --system b1 --split dev
python eval/run_eval.py --system b3 --split dev
```

First finalize prompts, supported formats, thresholds, scoring, model settings, code/config, split manifest and repeat count based on dev. Phase 03 selected PaddleOCR over Tesseract on matched dev evidence. Run a small matched dev-only pilot of the shortlisted Gemini 3.5 Flash-Lite and GPT-5.4 mini (verify availability, terms and prices at preflight). Choose one LLM for both B2/B3. Tag the frozen commit and deliberately run all three systems against the same holdouts in a single evaluation protocol. Do not include these commands in ordinary setup, CI or DVC dev reproduction.

```bash
python eval/run_eval.py --system b1 --split test
python eval/run_eval.py --system b2 --split test
python eval/run_eval.py --system b3 --split test
python eval/make_report.py --run-id <run_id>
```

Use all 100 primary dev and separate controlled dev for local OCR research; budget-select paid dev subsets before model calls. The planned default is one run per LLM-based system; repeat only if affordable and predeclared before freeze, reporting mean and spread when repeated. The total LLM API ceiling is US$6: planning allocation $0.60 model pilot, $1.40 dev experiments, $3.40 frozen evaluation, $0.60 contingency. Estimate conservative input/output and retry costs at current prices and reconcile actual usage before each owner-authorized paid run. Reserve remaining worst-case cost and stop before exceeding the cap. If the planned coverage is not affordable, revise the plan on dev and seek approval before freeze; never silently truncate successful-looking test results. Save run outputs in `eval/results/<run_id>/`; preserve revision, model, settings, prompts, dependency versions, costs, coverage and incomplete-run status. If test findings inform a change, retain the original report and use a fresh untouched holdout for any new held-out claim.

## Reporting and limitations (pending)

Generate `docs/results.md` and evaluation tables from saved files using `eval/make_report.py`. Categorize up to 20 observed failures with counts and safe examples (OCR, extraction, validation, routing, etc.). Qualify which fields and document formats were scoreable, dataset bias and limited distribution coverage. Never invent metrics or declare an unrun result successful. Keep detailed methods and paths in [Reports](reports/) and approved decisions in [Decision log](decisions.md).

## Dataset-specific scoring and planned success gates

| Cohort | Scoreable fields | Approval evaluation |
|---|---|---|
| Synthetic primary | Vendor/date/currency/total, eligible line amounts/subtotal/tax with documented inclusive/exclusive semantics | Only full-policy eligible cases; no imputation |
| CORD v2 | Annotated line items and money fields; Indonesian locale grouping dot and decimal comma (25.000 = 25000; 25.000,50 = 25000.50) | Extraction-only; missing vendor/date labels unscoreable |
| SROIE | Company, date, address, total; freeze source locale/date parser | Extraction-only; tax/items unscoreable |
| Controlled fictional | Complete expected labels, approval status and allowed/forbidden trajectories | Full policy; include >=8 eligible positives and distinct unsafe/exception cases |

Freeze locale and field eligibility on dev, not held-out labels; ambiguous unsupported formats require review. Dataset-specific scoring never changes approval rules. Proposed targets (not results): >=90% accuracy **per** primary key field (vendor/date/currency/total); >=80% primary document exact match; >=80% approval on controlled eligible positives; zero observed unsafe approvals and 100% critical safety assertions; zero observed silent errors among scoreable approvals, with denominator and coverage explicitly reported. No approvals means N/A, not demonstrated safety. Compare B3 and B2 honestly; even the enlarged real-receipt cohorts have partial labels; report document-level confidence intervals for applicable proportions (e.g. Wilson 95% intervals, with small/nonrepresentative-sample caveats), denominators, and per-cohort failure analysis. A small benchmark cannot establish production reliability. Report failed targets and do not tune on test. Larger holdout later only with budget approval.

## Early vendor eligibility audit (Milestone 1, before paid pilot)

Use only independent permitted source-train registry seed inputs and fictional predeclared vendors; keep registry seed and measured dev documents disjoint by base/group. Audit label-based lookup coverage, OCR-based matched coverage if available, false matches, unknown/ambiguous/unreadable counts, and other approval blockers (tax/adjustment, evidence, duplicate, format). Record methods and counts in the foundation notebook/report, not as held-out metrics. Use distinct known-vendor and unknown-vendor dev fixtures to verify both routes; after B3 is available rerun the actual funnel on dev. Registry label coverage is a feasibility diagnostic, not extraction or approval accuracy. Never register test vendors or select holdout by labels to inflate coverage. Natural low coverage is a limitation; at least eight predeclared controlled eligible cases keep the approval test meaningful. Report overall natural coverage separately from curated-positive coverage.

## Input quality and international coverage

Phase 03 measures local input quality screening on development only (false rejection of readable documents, missed unusable input, retry recovery and latency). Use identical initial screening for all three systems; report all submitted cases, intake and OCR re-upload/rejection counts with denominators, and accepted-document extraction results separately. Do not silently drop bad inputs. Phase 04 pinned the official SIX ISO 4217 code/minor-unit reference and tested evidence-linked currency/locale normalization including zero/three-place currencies, ambiguous symbols or separators, mixed evidence and contextual field synonyms. Unreadable or unsupported inputs are not auto-approved; readable layout novelty alone is not rejection evidence. Null optional fields are not mandatory failures; unclear meaning or missing required evidence is. No universal language/layout claim.

Phase 03 dev OCR research complete: compared identical selected images on both fixed candidate engines, report normalized whitespace-free CER and WER only on word-preserving references, score literal values only when present in reference text, with numerator and denominator. This is OCR evidence recall, not semantic extraction or approval accuracy. `eval/ocr_experiment.py` preserves matched original and preprocessing subsets; `eval/make_report.py --ocr` generates the local summary. Physical-quality calibration and both matched runs are executed. Selected fixed PP-OCRv5 mobile on CPU; original input first and at most one optional resize trial for missing evidence. No universal language support or semantic/approval metric is established.

Phase 04 local validation research: compare authored exact-label and contextual mapping examples, reference-driven Decimal formats, and known-valid/corrupted fictional candidate/evidence pairs. Report check outcomes (pass/fail/indeterminate) and intended blocker detection, not approval rates. The matched real dev OCR probe reports visible field hints, not field extraction correctness. Strict exact printed subtotal/tax/total sums (zero tolerance) and HALF_UP minor-unit quantization for an evidenced quantity × unit price are provisional dev policies; unsupported accounting structures and ambiguous formats require review. No reference locale, withheld label, calculated replacement or LLM confidence enters runtime verification.
