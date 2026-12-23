# Evaluation results

**Status: Phase 03 development-only OCR and physical quality research complete.** Both matched engines were measured; selected PaddleOCR mobile. LLM pilot, held-out end-to-end regression and deployment results have not been generated. Planned targets are specified in [Evaluation](evaluation.md); they are not measured scores. Generate the cohort-separated B1/B2/B3 metrics, coverage, trajectory and failure analysis from saved outputs via `eval/make_report.py`. Never substitute estimated metrics.

See [Phase 03 report](reports/03_ocr_engine_comparison.md) and local generated `eval/results/phase03/summary.md` for both matched engines, preprocessing, quality screen, local resource profile and bounded-retry proof. No held-out metrics. The measured literal recall is not semantic extraction or auto-approval accuracy. A readable nonreceipt is a separate semantic suitability check; zero observed false rejection on authored dev positives is not a guarantee for production.
