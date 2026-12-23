# Phase 03 - OCR Engine Comparison and Selection

**Status: Complete (local development scope, 23 Dec 2026).** Selected PaddleOCR mobile. Phase 04 not started; no held-out data, paid LLM inference or AWS provisioning.

## 1. Research and experimental setup

Reviewed [PaddleOCR 3.0.3 quick start](https://www.paddleocr.ai/v3.0.3/en/quick_start.html), [versioned pipeline and output API](https://www.paddleocr.ai/v3.0.3/en/version3.x/pipeline_usage/OCR.html), [Tesseract CLI](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html), and [Windows installation](https://tesseract-ocr.github.io/tessdoc/Installation.html). Both are pretrained local engines; no OCR training was performed.

The pinned dev loader reads 50 Pakistan synthetic images, 50 international synthetic train photos (10 each DE, FR, IT, UK, US), and 16 authored dev controlled PNGs. The 20 golden primary images form a subset, not extra validation/test data. Original inputs: 116 cases per engine. Four preprocessing variants: same 20 golden + 16 controlled, 36 each. Total 260 attempts per engine, identical ID/variant pairs. No reference locale chooses the OCR configuration; no quarantined SROIE or held-out images were opened.

Environment: Python 3.11.9, Windows CPU, NumPy 2.3.5, Pillow 13.0.0, pyarrow 23.0.1, psutil 7.2.2; exact dependency pins verified (`dependency_check.json`). Tesseract 5.4.0.20240606, English data, PSM 6/OEM 1, four-thread limit. PaddleOCR/PaddleX 3.0.3 and PaddlePaddle 3.0.0; mobile PP-OCRv5 detection/recognition, CPU 4 threads, MKL-DNN enabled, orientation/unwarping disabled. Initial PaddleX 3.8.0 caused a real signature mismatch despite pip check; align and pin to 3.0.3. Default server and unaccelerated mobile runs were interrupted for CPU practicality and are not scored. The accelerated mobile smoke and matched completed run alone represent Paddle in the comparison. Both final synthetic smokes passed with local model files. Local file digests are recorded in `model_fingerprints.json` and pinned in `app/core/ocr.py` for the mobile model. Weights and raw inputs remain ignored local files; no automatic network download at initialization.

## 2. Measurements (generated evidence)

The following is the generated report from `eval/make_report.py --ocr` using the final `quality.json`, `tesseract.json`, `paddle.json`, both RSS profiles, `smoke.json` and `selected_ocr_check.json` in `eval/results/phase03`. These are development measurements, not held-out accuracy.

### Generated development-only OCR research

Physical input quality is not receipt semantics, field extraction, or approval accuracy.

- Matched development cases: 116
- Median local quality measurement time: 23.63 ms
- Environment: {'python': '3.11.9', 'platform': 'Windows-10-10.0.19045-SP0', 'libraries': {'numpy': '2.3.5', 'Pillow': '13.0.0', 'pyarrow': '23.0.1'}}

| Policy | Presumed-readable primary reuploads | Labeled readable reuploads | Physical unusable reuploads | Readable nonreceipt reuploads |
|---|---:|---:|---:|---:|
| percentile_only | 0/100 | 1/12 | 1/3 | 0/1 |
| brightness_only | 50/100 | 10/12 | 2/3 | 1/1 |
| conservative | 0/100 | 0/12 | 3/3 | 0/1 |
| edge_64 | 0/100 | 0/12 | 3/3 | 0/1 |
| edge_128 | 0/100 | 0/12 | 3/3 | 0/1 |

- Primary borderline cases continuing to OCR: 6/100
- Unreadable physical fixtures and semantic non-receipt are reported separately.
- Primary receipts are presumed readable, not independently adjudicated for readability.
- Dev calibration is not a held-out reliability estimate.
- Thresholds: {'min_edge': 100, 'low_contrast_std': 2.0, 'low_contrast_range': 10.0, 'blur_variance': 1.0, 'blur_std': 15.0, 'borderline_edge': 300, 'borderline_variance': 120.0}

## OCR recognition results


### tesseract

Configuration: {'version': 'tesseract v5.4.0.20240606', 'language': 'eng', 'available_languages': ['eng', 'osd'], 'psm': 6, 'oem': 1}

| Cohort | Nonempty OCR | CER | WER | Total literal recall | Median ms |
|---|---:|---:|---:|---:|---:|
| all | 115/116 | 33.7% | 12.6% | 95/96 (99.0%) | 460.06 |
| controlled | 15/16 | 15.3% | 25.8% | 8/8 (100.0%) | 373.87 |
| intl | 50/50 | 30.6% | 10.4% | 49/50 (98.0%) | 615.47 |
| pk | 50/50 | 38.9% | N/A | 38/38 (100.0%) | 388.86 |
| primary-only | 100/100 | 34.9% | 10.4% | 87/88 (98.9%) | 484.76 |

**Primary-only literal evidence:** currency: 80/80 (100.0%); date: 95/100 (95.0%); subtotal: 42/47 (89.4%); tax: 46/50 (92.0%); total: 87/88 (98.9%); vendor: 95/100 (95.0%)

| International locale (no oracle language hint) | Nonempty | CER | Total literal recall |
|---|---:|---:|---:|
| DE | 10/10 | 29.8% | 10/10 (100.0%) |
| FR | 10/10 | 30.7% | 10/10 (100.0%) |
| IT | 10/10 | 29.4% | 9/10 (90.0%) |
| UK | 10/10 | 32.0% | 10/10 (100.0%) |
| US | 10/10 | 31.0% | 10/10 (100.0%) |

| Variant (same golden + controlled dev subset) | Nonempty | CER | Total literal recall | Median ms |
|---|---:|---:|---:|---:|
| original | 35/36 | 29.9% | 26/26 (100.0%) | 415.10 |
| gray | 35/36 | 29.9% | 26/26 (100.0%) | 387.66 |
| contrast | 35/36 | 29.9% | 26/26 (100.0%) | 385.34 |
| denoise | 36/36 | 38.3% | 19/26 (73.1%) | 420.03 |
| resize | 35/36 | 29.1% | 26/26 (100.0%) | 626.80 |

- Fixed contrast retry: 0/1 empty/error cases returned text (not field validation; N/A when denominator zero).

- 8-document fresh-process profile: sampled peak process-tree RSS 179.4 MiB; includes loaded dev data, initialization and subprocesses; not AWS sizing.
- Initialization: 21.07 ms; profile OCR median: 622.66 ms; nonempty: 8/8.

### paddle

Configuration: {'paddleocr': '3.0.3', 'paddlepaddle': '3.0.0', 'paddlex': '3.0.3', 'device': 'cpu', 'use_doc_orientation_classify': False, 'use_doc_unwarping': False, 'use_textline_orientation': False, 'enable_mkldnn': True, 'cpu_threads': 4, 'text_detection_model_name': 'PP-OCRv5_mobile_det', 'text_recognition_model_name': 'PP-OCRv5_mobile_rec'}

| Cohort | Nonempty OCR | CER | WER | Total literal recall | Median ms |
|---|---:|---:|---:|---:|---:|
| all | 113/116 | 34.1% | 18.1% | 95/96 (99.0%) | 2877.70 |
| controlled | 13/16 | 23.5% | 26.7% | 7/8 (87.5%) | 1940.19 |
| intl | 50/50 | 31.3% | 16.6% | 50/50 (100.0%) | 3392.42 |
| pk | 50/50 | 38.0% | N/A | 38/38 (100.0%) | 2692.30 |
| primary-only | 100/100 | 34.8% | 16.6% | 88/88 (100.0%) | 2980.54 |

**Primary-only literal evidence:** currency: 80/80 (100.0%); date: 99/100 (99.0%); subtotal: 47/47 (100.0%); tax: 50/50 (100.0%); total: 88/88 (100.0%); vendor: 100/100 (100.0%)

| International locale (no oracle language hint) | Nonempty | CER | Total literal recall |
|---|---:|---:|---:|
| DE | 10/10 | 30.0% | 10/10 (100.0%) |
| FR | 10/10 | 30.8% | 10/10 (100.0%) |
| IT | 10/10 | 31.6% | 10/10 (100.0%) |
| UK | 10/10 | 31.5% | 10/10 (100.0%) |
| US | 10/10 | 32.4% | 10/10 (100.0%) |

| Variant (same golden + controlled dev subset) | Nonempty | CER | Total literal recall | Median ms |
|---|---:|---:|---:|---:|
| original | 33/36 | 31.1% | 25/26 (96.2%) | 2438.74 |
| gray | 33/36 | 31.1% | 25/26 (96.2%) | 2568.16 |
| contrast | 34/36 | 29.3% | 25/26 (96.2%) | 2441.08 |
| denoise | 33/36 | 37.2% | 22/26 (84.6%) | 2405.11 |
| resize | 33/36 | 32.3% | 26/26 (100.0%) | 3290.93 |

- Fixed contrast retry: 1/3 empty/error cases returned text (not field validation; N/A when denominator zero).

- 8-document fresh-process profile: sampled peak process-tree RSS 931.8 MiB; includes loaded dev data, initialization and subprocesses; not AWS sizing.
- Initialization: 8896.57 ms; profile OCR median: 2813.68 ms; nonempty: 8/8.

- Matched exact document/variant pairs: PASS (260 per engine).

## Dev-only selection recommendation

Predeclared order: primary total literal recall, pooled printed total/subtotal/tax recall, lower normalized CER, then lower median local latency. This is engineering calibration, not a statistical significance test or validated auto-approval accuracy.

| Engine | Total literal recall | Pooled money recall | CER | Median ms |
|---|---:|---:|---:|---:|
| paddle | 100.0% | 100.0% | 34.8% | 2980.54 |
| tesseract | 98.9% | 94.6% | 34.9% | 484.76 |

- Ranked first by declared criteria: **paddle**. Review failure categories, language coverage and resource profile before pinning deployment defaults.

- Synthetic smoke: tesseract=pass, paddle=pass

## Local selected-engine verification

- Duplicate dev fixture (review still required, routing not executed): original=ok, total literal hit=0; resize=ok, total literal hit=1. Retry trigger uses a reference literal only in this offline experiment.
- Hard quality screens: severe_blur=reupload, OCR attempts=0; low_resolution=reupload, OCR attempts=0; low_contrast=reupload, OCR attempts=0.
- Contrast recovery above is an experimental ablation, not the selected retry policy. Paddle original empty cases screened as physically unusable: 3/3.

Only comparable completed runs can support engine selection; all engine results are development-only. Zero paid model calls.

## 3. Findings and selected policy

- Use the combined physical gate, not brightness alone. Native grayscale metrics: min side < 100 pixels => low resolution; stddev < 2 AND percentile range < 10 => insufficient contrast; Laplacian variance < 1 AND stddev < 15 => severe blur. Otherwise min side < 300 or Laplacian variance < 120 is borderline and continues to OCR. Edges 64/100/128 tied in the small dev study; 100 is provisional engineering calibration. A readable nonreceipt requires later semantic validation; no global null-count rejection.
- Choose PaddleOCR because printed financial evidence is more important for this project than speed (100% pooled literal recall vs 94.6% on scoreable primary data). Tesseract is a faster reference candidate and has lower international WER; the decision is not a blanket claim that Paddle wins every metric. Across all original images including controlled cases, both engines scored 95/96 total literal hits. Both engines recognized text on all 100 primary images. The three Paddle empties belong to hard-screened cases, so contrast recovery on one of those is **not** a runtime-eligible recovery; it is an offline ablation.
- Use original RGB after EXIF orientation by default. Denoise damages total evidence; contrast and grayscale do not improve matched total recall. The optional grayscale 2x resize restored one missed total in a readable duplicate fixture (25/26 to 26/26 on the matched subset). The live selected helper reproduced the same miss/hit and retained both attempts. This fixture must still be reviewed for duplicate risk; no approval was executed. The demonstration uses reference values only as an offline oracle, not runtime logic. Default no retry; a deterministic evidence-derived callback may request at most one resize. A dependency exception is a distinct system failure, not physical rejection. Actual graph recovery, persistence and timeout/restart handling are later phases.
- Keep recognized OCR lines and valid boxes or null; evidence coordinates belong to each processed image. Record source and processed dimensions, attempt number and variant; never overwrite the original evidence. Input file limits and safe PDF decoding (including multi-page rejection) are not yet integrated. Caller must enforce source and resized pixel limits. Phase 04 will interpret amounts/currency and canonical field meanings from source evidence; OCR does not convert currencies or validate financial math.
- Sampled process-tree RSS (including dev loader and initialization) and median local inference time are only local CPU measurements, not AWS sizing or end-to-end latency. Fresh Paddle initialization was approximately 8.9 s. CER is casefolded, whitespace-free edit distance / reference characters; WER uses word-preserving references only (Pakistan N/A). Reference literal recall requires value to be present in the ground-truth transcript and uses numeric token boundaries; it does not prove semantic field association, complete extraction, or correctness of approval. Missing/unusable labels are not scored as errors. Locale coverage is limited to the tested receipts; other scripts/languages, arbitrary layouts, true camera conditions, invoices and PDFs remain unproven.

## 4. Implementation and reproduction

| File | Responsibility |
|---|---|
| `app/core/document_quality.py` | Typed local metrics, screening status/reason |
| `app/core/ocr.py` | Both adapters, line/box parsing, preprocessing, selected model constructor and fingerprint check, bounded retry result |
| `eval/ocr_dev_data.py` | Source/dataset fingerprint checks and dev-only loader |
| `eval/ocr_experiment.py` | Matched quality, recognition, preprocessing and literal metrics |
| `eval/ocr_preflight.py`, `eval/ocr_profile.py` | Synthetic real-engine smoke and local process-tree RSS profiling |
| `eval/ocr_selected_check.py` | Repeatable live bounded-retry/hard-screen proof with dev fixtures |
| `eval/make_report.py` | Generate comparable local research summary |
| `tests/unit/test_document_quality.py`, `tests/unit/test_ocr_contract.py` | Deterministic quality, parsing, evidence, model and recovery contract tests |
| `notebooks/03_ocr_engine_comparison.ipynb` | Executed research, measured comparisons and selected retry check |

For clean setup, use the venv pins and verified official model artifacts. Set `DOCFLOW_OCR_MODEL_DIR` to a directory containing the exact `PP-OCRv5_mobile_det` and `PP-OCRv5_mobile_rec` folders, or put them under `data/ocr_cache/paddlex/official_models`. Required files for each are `inference.json`, `inference.pdiparams` and `inference.yml` matching `MOBILE_MODEL_SHA256`. Missing or changed weights fail closed. Provision them with normal authorized downloads using the official versioned guide; startup never implicitly fetches model weights. The benchmark additionally requires Tesseract installed externally (English language pack). If not on PATH/default location set `DOCFLOW_TESSERACT_EXE`. Use the installed versions, not unpinned upgrades.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,datasets,quality,ocr-paddle,ocr-profile]"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m eval.ocr_preflight --engine both
.\.venv\Scripts\python.exe -m eval.ocr_experiment --engine quality
.\.venv\Scripts\python.exe -m eval.ocr_experiment --engine both
.\.venv\Scripts\python.exe -m eval.ocr_profile --engine tesseract
.\.venv\Scripts\python.exe -m eval.ocr_profile --engine paddle
.\.venv\Scripts\python.exe -m eval.ocr_selected_check
.\.venv\Scripts\python.exe eval/make_report.py --ocr
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\python.exe -m pytest -q
```

The full benchmark takes time on CPU; do not repeat just to read saved results. The real profile, smoke and selected-check commands can be rerun individually. No documents go to a provider. Use local stable dependencies and restore exact model hashes rather than silently replacing weights.

## 5. Local Phase 03 acceptance

- [x] Verified pinned local dependencies and both real engine smokes.
- [x] Same 116 development original cases, same 36-case matched preprocessing subset and full metrics for both engines.
- [x] Calibrated physical quality screen and verified no OCR on hard-rejected cases.
- [x] Selected and pinned lightweight local Paddle, profiled both candidates and verified single optional resize recovery, original evidence retention, typed failures and model fingerprints.
- [x] Executed notebook, local reports and core documentation synchronized; Ruff lint/format, 29 local pytest tests and pip check pass.

Deferred by design: unrestricted multilingual document support, upload/PDF integration, semantic extraction, production graph persistence, LLM pilot, frozen holdout (SROIE quarantine, CORD privacy and cost preflight), hosted CI and AWS deployment. One graph, seven MCP tools, four n8n workflows, US$6 paid LLM API ceiling and US$100 annual AWS credit unchanged. No additional services or spend.
