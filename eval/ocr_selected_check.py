"""Live dev-only check of selected OCR and bounded retry; save aggregate evidence."""

import io
from dataclasses import asdict

from PIL import Image

from app.core.ocr import create_selected_ocr, recognize_with_bounded_retry
from eval.ocr_dev_data import load_dev
from eval.ocr_experiment import save, score
from eval.ocr_preflight import configure_benchmark_cache


def main():
    configure_benchmark_cache()
    samples = load_dev()
    engine = create_selected_ocr()
    duplicate = next(s for s in samples if s.stratum == "duplicate")

    # Offline evaluation oracle ONLY, not production retry logic. In production,
    # the caller must use missing required evidence from deterministic validation.
    def total_hit(attempt):
        return score(duplicate, attempt.result.text if attempt.result else "")["evidence_hits"].get(
            "total"
        )

    with Image.open(io.BytesIO(duplicate.image)) as image:
        run = recognize_with_bounded_retry(image, engine, retry_if=lambda a: total_hit(a) == 0)
    attempts = []
    for a in (run.initial, run.retry):
        if a is not None:
            attempts.append(
                {
                    "number": a.number,
                    "variant": a.variant,
                    "status": a.status,
                    "source_size": a.source_size,
                    "processed_size": a.processed_size,
                    "total_literal_hit": total_hit(a),
                }
            )
    rejected = []
    for s in samples:
        if s.quality in {"severe_blur", "low_resolution", "low_contrast"}:
            with Image.open(io.BytesIO(s.image)) as image:
                check = recognize_with_bounded_retry(image, engine, retry_if=lambda _: True)
            rejected.append(
                {
                    "scenario": s.stratum,
                    "quality": asdict(check.quality),
                    "attempts": int(check.initial is not None) + int(check.retry is not None),
                }
            )
    result = {
        "configuration": engine.metadata(),
        "fixture": "duplicate (must still go to review; no routing executed)",
        "retry_trigger": "dev-only reference literal check; not production logic",
        "quality": asdict(run.quality),
        "attempts": attempts,
        "hard_screen": rejected,
        "paid_calls": 0,
    }
    save("selected_ocr_check.json", result)
    print(result, flush=True)
    if len(attempts) != 2 or [x["total_literal_hit"] for x in attempts] != [0, 1]:
        raise RuntimeError("The expected development-only retry result was not reproduced")
    assert len(rejected) == 3 and all(r["attempts"] == 0 for r in rejected)


if __name__ == "__main__":
    main()
