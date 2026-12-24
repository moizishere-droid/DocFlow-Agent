"""Measure field-hint coverage on golden/controlled development OCR, not extraction accuracy."""

import io
import json
from collections import Counter

from PIL import Image

from app.core.field_mapping import adjustment_signals, line_label
from app.core.ocr import create_selected_ocr, recognize_with_bounded_retry
from eval.ocr_dev_data import ROOT, load_dev
from eval.ocr_preflight import configure_benchmark_cache
from eval.phase04_experiment import OUT


def probe():
    configure_benchmark_cache()
    golden = set((ROOT / "data/splits/golden_ids.txt").read_text().splitlines())
    dev = [s for s in load_dev() if s.id in golden or s.cohort == "controlled"]
    assert len(dev) == 36
    engine = create_selected_ocr()
    groups = {}
    for index, sample in enumerate(dev, start=1):
        group = groups.setdefault(sample.cohort, Counter())
        group["submitted"] += 1
        with Image.open(io.BytesIO(sample.image)) as image:
            run = recognize_with_bounded_retry(image, engine)
        if run.quality.status == "reupload":
            group["screened"] += 1
        elif run.initial is not None and run.initial.status == "ok":
            group["nonempty"] += 1
            lines = [line.text for line in run.initial.result.lines]
            roles = {line_label(line) for line in lines} - {None}
            for role in roles:
                group[f"hint_{role}"] += 1
            if adjustment_signals(lines):
                group["adjustment_signal"] += 1
        else:
            group["ocr_empty_or_error"] += 1
        if index % 5 == 0:
            print(f"Processed dev case {index}/{len(dev)}", flush=True)
    result = {
        "scope": "20 golden primary + 16 controlled dev; document-level visible label hint coverage only; no extracted candidate, no accuracy or approval rate",
        "groups": groups,
        "engine": engine.metadata(),
        "paid_calls": 0,
        "heldout_used": False,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ocr_hint_probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    probe()
