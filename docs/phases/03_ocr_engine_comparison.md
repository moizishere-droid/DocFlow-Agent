# Phase 03 - OCR Engine Comparison and Selection

**Status: Complete (local development scope).** Phase 04 has not started. Final held-out evaluation and production integration are separate gates.

| Decision | Why | Trade-off / limitation |
|---|---|---|
| Compare Tesseract with PaddleOCR on identical images | Fair, reproducible comparison; prioritize printed financial evidence over speed | 100 primary dev and 16 controlled cases, not a representative production test |
| Select PaddleOCR 3.0.3 with PP-OCRv5 mobile, PaddlePaddle 3.0.0 and PaddleX 3.0.3 | Recovered all 185 scoreable primary monetary literals vs 175 for Tesseract | Median primary runtime ~2.98 s vs ~0.48 s; sampled RSS ~932 MiB vs ~179 MiB. Deployment sizing still pending |
| Use CPU, 4 threads, MKL-DNN, verified local model files | No GPU, paid service or implicit model download; reproducible weights | Fixed model supports only experimentally tested formats; orientation/unwarping disabled |
| Screen physical image quality with NumPy and Pillow first | Reject clearly blurred/low-resolution/low-contrast inputs before OCR; preserve borderline/readable unfamiliar layouts | Conservative thresholds calibrated on a small synthetic dev set; nonreceipt needs semantic validation |
| Original input first; optional single 2x grayscale resize | Resize recovered a missed total in a readable controlled duplicate, whereas denoise lost financial evidence | Slower; retry only for missing evidence, not default; original preserved, duplicate still review-only |
| Retain original OCR lines and valid boxes | Later exact source verification; no invented numbers or coordinates | Boxes belong to processed image sizes; persist attempts/map evidence later |
| Evidence recall, CER, WER, latency, RSS | Different metrics reveal different trade-offs | Literal presence is not correct field association; Pakistan references lack spaces so WER N/A; no held-out accuracy |

## Local verification

Both engines completed 260 matched attempts each. The combined quality gate rejected 3/3 physically unusable controlled cases, 0/12 readable controlled cases and 0/100 presumed-readable primary cases. The selected runtime reproduced a missed total recovery (original missed; resize found), and made zero OCR attempts for each hard-screen fixture. Both synthetic engine smoke checks passed. No paid LLM calls or AWS resources. See generated `eval/results/phase03/summary.md`, [detailed report](../reports/03_ocr_engine_comparison.md) and [executed notebook](../../notebooks/03_ocr_engine_comparison.ipynb).

## Boundary and next phase

Phase 04 will implement structured schemas, currency/locale interpretation and deterministic validators. Phase 07 will persist and enforce the total recovery budget; Phase 09 will integrate safe uploads and source highlighting. Receipt proof, not OCR confidence, will determine approval. SROIE quarantine, CORD privacy and held-out cost/freeze gates remain unchanged.
