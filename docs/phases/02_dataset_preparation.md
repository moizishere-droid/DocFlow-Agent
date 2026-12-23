# Phase 02 — Dataset preparation: interview decisions

**Status:** Phase 02 local preparation completed; final evaluation freeze deferred by owner. See [detailed report](../reports/02_dataset_preparation.md) and [executed research notebook](../../notebooks/02_dataset_preparation.ipynb).

| Decision | Why | Alternative / trade-off |
|---|---|---|
| Pakistan + international synthetic primary | PKR/local relevance plus international locale/format variation with comprehensive labels | Pakistan alone is one template; synthetic evidence is not real-world proof |
| CORD partial-label external, SROIE quarantined | Test real receipt extraction on available labels without inventing missing annotations; original SROIE terms inaccessible | Do not silently replace or imply license clearance; wait for original terms or explicit approved alternative |
| Raw files in ignored local `data/raw/` | Reproducible project layout; keep original downloads as backup and never commit source files | Uses additional local disk; SROIE still quarantined |
| Expanded development and provisional holdout | 100 dev, 20 golden from dev, 200 target; better variety and measured uncertainty | Paid subset and final freeze subject to cost/source preflight; no universal performance claim |
| Hash-pinned files and deterministic IDs | Reproducible source version and sampling; paired variants, inspected Pakistan IDs and vendor group separation | Hashes/near-duplicate heuristics cannot prove independent layouts |
| Separate independent vendor seed | No leakage from test labels; exposes natural novelty | Exact normalized matches only; fewer eligible automatic approvals are honest |
| Preserve original currencies and absent values | Use versioned ISO currency/minor-unit reference in Phase 04; exact printed evidence and no invented unit prices | Unknown/ambiguous/mixed currency and unsupported adjustments/tax remain review-only; no conversion |
| Early local input quality gate | Avoid unnecessary OCR/LLM cost for clearly unusable documents | Calibrate false rejects on dev in Phase 03; readable novel layouts and optional nulls are not rejection signals |
| Contextual semantic mapping | Different languages/labels can map to canonical fields with exact source spans | Amount due and gross total may differ; ambiguous meaning requires review; no universal language claim |
| Controlled fictional positives/negatives | Verify full-policy behavior and distinct failure types; explicit expectations | Authored cases are white-box, not real receipt generalization; no model metrics yet |
| Provisional rather than frozen test IDs | Honor source rights, privacy and pre-freeze cost gate | Delays final test; dev experiments can proceed without test outputs |

**Interview takeaway:** Dataset audit measures the quality and eligibility of test inputs. Reference coverage is not extraction accuracy or automatic approval. We use dev to improve OCR and rules; test exists to evaluate, not tune. Explain source-level missing annotations versus values genuinely missing from a receipt.


## Evidence and what to explain in an interview

| Experiment | Result | What it means |
|---|---|---|
| Source hashes and dev image decode | 6 verified files; 100/100 development images decode with unique hashes | Correct input files, not extraction accuracy |
| Split isolation | 100 dev, 20 golden from dev, independent registry and provisional IDs disjoint | Avoid tuning on test; golden is development regression evidence |
| Monetary label arithmetic | 50/50 Pakistan; 40/40 international inclusive; 10/10 exclusive | Label consistency and different tax semantics; not agent correctness |
| Vendor reference coverage | 50/50 Pakistan and 16/50 international (32%) | Keep unknown vendors review-only; the low international coverage is an honest limitation |
| Controlled dev fixtures | 16/16 decoded (including deliberately degraded inputs) | Expected outcomes are authored labels, not proven workflow behavior |

## Why the evaluation prerequisites are deferred

CORD privacy, SROIE original terms and the cost-backed final test freeze are safeguards for later evaluation, not unfinished local Phase 02 preparation. The owner approved quarantine and deferred selection. We cannot honestly mark those safeguards as passed. Phase 03 compares OCR and calibrates the local quality gate on dev; Phase 04 builds the currency/semantic evidence validators; Phase 05 builds B1; Phase 11 completes the approved held-out evaluation. The actual approval rate remains unknown until agent execution.

Notebook outputs and aggregate report are generated locally using system Python 3.11. Optional dataset dependency installation in the project venv still needs verification.

**Budget:** 200 target held-out cases (170 provisional, 30 SROIE blocked) imply a maximum 1,000 paid extraction calls for full comparison, not estimated charge. Local experiments use all 100 dev, paid runs use cost-approved subsets. The $6 total LLM ceiling and $100 AWS credit are unchanged. No paid calls.
