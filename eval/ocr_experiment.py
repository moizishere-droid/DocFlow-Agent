"""Dev-only experiments. Output local aggregates; never sends a document to a provider."""

import argparse
import hashlib
import importlib.metadata
import io
import json
import platform
import re
import statistics
import time
import unicodedata
from collections import Counter
from dataclasses import asdict, replace
from decimal import Decimal, InvalidOperation

from app.core.document_quality import QualityThresholds, assess_quality, measure_image
from app.core.ocr import PaddleOCRCandidate, TesseractOCR, preprocess
from eval.ocr_dev_data import ROOT, load_dev

OUT = ROOT / "eval/results/phase03"


def save(name, data):
    OUT.mkdir(parents=True, exist_ok=True)
    data["dev_manifest_sha256"] = hashlib.sha256(
        (ROOT / "data/prepared/dev_manifest.json").read_bytes()
    ).hexdigest()
    data["environment"] = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "libraries": {
            name: importlib.metadata.version(name) for name in ("numpy", "Pillow", "pyarrow")
        },
    }
    (OUT / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def quality_experiment(samples):
    from PIL import Image

    rows = []
    for s in samples:
        with Image.open(io.BytesIO(s.image)) as image:
            start = time.perf_counter()
            metrics = measure_image(image)
            elapsed = (time.perf_counter() - start) * 1000
        rows.append((s, metrics, elapsed))
    hard = {"severe_blur", "low_resolution", "low_contrast"}
    known_readable = {"normal", "cropped_readable"}

    def summarize(policy):
        decisions = [(s, policy(m)) for s, m, _ in rows]
        groups = {
            "primary_proxy": [d for d in decisions if d[0].cohort != "controlled"],
            "controlled_readable": [d for d in decisions if d[0].quality in known_readable],
            "controlled_physical_unusable": [d for d in decisions if d[0].quality in hard],
            "controlled_nonreceipt": [d for d in decisions if d[0].quality == "non_receipt"],
        }
        return {
            k: {
                "count": len(v),
                "reupload": sum(d[1] == "reupload" for d in v),
                "borderline": sum(d[1] == "borderline" for d in v),
                "continue": sum(d[1] == "continue" for d in v),
            }
            for k, v in groups.items()
        }

    thresholds = QualityThresholds()
    policies = {
        "percentile_only": lambda m: "reupload" if m.percentile_range < 10 else "continue",
        "brightness_only": lambda m: "reupload" if m.mean_intensity > 250 else "continue",
        "conservative": lambda m: assess_quality(m, thresholds).status,
        "edge_64": lambda m: assess_quality(m, replace(thresholds, min_edge=64)).status,
        "edge_128": lambda m: assess_quality(m, replace(thresholds, min_edge=128)).status,
    }
    result = {
        "sample_count": len(rows),
        "cohorts": dict(Counter(s.cohort for s, _, _ in rows)),
        "thresholds": asdict(thresholds),
        "policy_comparison": {k: summarize(p) for k, p in policies.items()},
        "controlled_cases": [
            {
                "scenario": s.stratum,
                "quality_label": s.quality,
                **asdict(m),
                "decision": asdict(assess_quality(m)),
            }
            for s, m, _ in rows
            if s.cohort == "controlled"
        ],
        "median_measurement_ms": statistics.median(t for _, _, t in rows),
        "paid_calls": 0,
        "status": "dev_calibration_only",
    }
    save("quality.json", result)
    return result


def norm(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def distance(a, b):
    """Levenshtein distance for text or token sequences."""
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (x != y)))
        previous = current
    return previous[-1]


def literal_options(key, value):
    if value is None or isinstance(value, (dict, list)):
        return []
    if key not in ("total", "subtotal", "tax"):
        # Only explicitly referenced currency code, not an inferred symbol conversion.
        return [str(value)] if str(value).strip() else []
    try:
        d = Decimal(str(value))
    except InvalidOperation:
        return []
    if not d.is_finite():
        return []
    options = set()
    for places in range(4):
        s = format(d, f".{places}f")
        if Decimal(s) != d:
            continue
        grouped = format(d, f",.{places}f")
        for text in (s, grouped):
            options.add(text)
            options.add(text.translate(str.maketrans(",.", ".,")))
            options.add(text.replace(",", " "))
    return sorted(options, key=lambda x: (-len(x), x))


def matches(text, literal, key):
    text, literal = norm(text), norm(literal)
    if key in ("total", "subtotal", "tax"):
        return bool(re.search(r"(?<![\d.,])" + re.escape(literal) + r"(?![\d.,])", text))
    if key == "currency":
        return bool(re.search(r"(?<![a-z])" + re.escape(literal) + r"(?![a-z])", text))
    return literal.replace(" ", "") in text.replace(" ", "")


def score(sample, text):
    ref = norm(sample.transcript)
    if sample.quality in ("non_receipt", "cropped_readable"):
        # Full reference text does not describe a cropped or non-receipt image.
        ref = ""
    pred = norm(text)
    a, b = ref.replace(" ", ""), pred.replace(" ", "")
    char = [distance(a, b), len(a)] if a else None
    words = (
        [distance(ref.split(), pred.split()), len(ref.split())]
        if ref and sample.cohort != "pk"
        else None
    )
    evidence = {}
    if ref:
        for k, v in sample.fields.items():
            opts = [x for x in literal_options(k, v) if matches(sample.transcript, x, k)]
            if opts:
                evidence[k] = int(any(matches(text, x, k) for x in opts))
    return {"cer_counts": char, "wer_counts": words, "evidence_hits": evidence}


def summarize_ocr(rows):
    out = {}
    for k in sorted({r["cohort"] for r in rows} | {"all"}):
        group = [r for r in rows if k == "all" or r["cohort"] == k]
        scores = {}
        for metric in ("cer_counts", "wer_counts"):
            values = [r[metric] for r in group if r[metric] is not None]
            n = sum(v[1] for v in values)
            scores[metric.replace("_counts", "")] = {
                "errors": sum(v[0] for v in values),
                "denominator": n,
                "rate": sum(v[0] for v in values) / n if n else None,
                "documents": len(values),
            }
        fields = {}
        for field in sorted({f for r in group for f in r["evidence_hits"]}):
            values = [r["evidence_hits"][field] for r in group if field in r["evidence_hits"]]
            fields[field] = {
                "hits": sum(values),
                "eligible": len(values),
                "rate": sum(values) / len(values),
            }
        out[k] = {
            "documents": len(group),
            "success_with_text": sum(r["status"] == "ok" for r in group),
            "errors": dict(Counter(r["status"] for r in group)),
            "median_ms": statistics.median(r["ms"] for r in group),
            "evidence": fields,
            **scores,
        }
    return out


def run_engine(
    engine_name,
    samples,
    tesseract_language="eng",
    paddle_language="en",
    paddle_version="PP-OCRv5",
    paddle_variant="mobile",
):
    from PIL import Image, ImageOps

    if engine_name == "paddle":
        from eval.ocr_preflight import configure_benchmark_cache

        configure_benchmark_cache()
    start = time.perf_counter()
    engine = (
        TesseractOCR(tesseract_language)
        if engine_name == "tesseract"
        else PaddleOCRCandidate(paddle_language, paddle_version, paddle_variant)
    )
    meta = engine.metadata()
    if engine_name == "tesseract" and not set(tesseract_language.split("+")).issubset(
        set(meta["available_languages"])
    ):
        raise RuntimeError("Requested Tesseract language packs not installed")
    # One warm-up from the selected dev set, not scored. For Tesseract each process starts fresh.
    with Image.open(io.BytesIO(samples[0].image)) as image:
        engine.recognize(ImageOps.exif_transpose(image).convert("RGB"))
    setup_ms = (time.perf_counter() - start) * 1000
    golden = set((ROOT / "data/splits/golden_ids.txt").read_text().splitlines())
    rows = []
    for variant in ("original", "gray", "contrast", "denoise", "resize"):
        chosen = (
            samples
            if variant == "original"
            else [s for s in samples if s.id in golden or s.cohort == "controlled"]
        )
        for index, s in enumerate(chosen, start=1):
            with Image.open(io.BytesIO(s.image)) as image:
                image = ImageOps.exif_transpose(image)
                start = time.perf_counter()
                try:
                    processed = preprocess(image, variant)
                    result = engine.recognize(processed)
                    text = result.text
                    status = "ok" if text.strip() else "empty"
                    boxes = sum(line.box is not None for line in result.lines)
                except Exception as exc:
                    text = ""
                    boxes = 0
                    status = "error:" + type(exc).__name__
                elapsed = (time.perf_counter() - start) * 1000
            rows.append(
                {
                    "id": s.id,
                    "cohort": s.cohort,
                    "stratum": s.stratum,
                    "variant": variant,
                    "status": status,
                    "ms": elapsed,
                    "boxes": boxes,
                    **score(s, text),
                }
            )
            if index % 10 == 0:
                save(
                    f"{engine_name}_progress.json",
                    {"status": "partial", "metadata": meta, "rows": rows},
                )
                print(f"{engine_name} {variant}: {index}/{len(chosen)} attempted", flush=True)
        print(f"{engine_name} {variant}: {len(chosen)} attempted", flush=True)
        save(f"{engine_name}_progress.json", {"status": "partial", "metadata": meta, "rows": rows})
    original = [r for r in rows if r["variant"] == "original"]
    subset = {
        v: summarize_ocr(
            [
                r
                for r in rows
                if r["variant"] == v and (r["id"] in golden or r["cohort"] == "controlled")
            ]
        )
        for v in ("original", "gray", "contrast", "denoise", "resize")
    }
    # Candidate recovery: measure one fixed contrast retry of original empty/error cases within matched subset.
    retry = {r["id"]: r for r in rows if r["variant"] == "contrast"}
    eligible = [r for r in original if r["status"] != "ok" and r["id"] in retry]
    data = {
        "status": "executed",
        "engine": engine_name,
        "metadata": meta,
        "setup_ms": setup_ms,
        "baseline": summarize_ocr(original),
        "preprocessing_matched_subset": subset,
        "retry_empty_or_error": {
            "eligible": len(eligible),
            "recovered_text": sum(retry[r["id"]]["status"] == "ok" for r in eligible),
        },
        "rows": rows,
        "paid_calls": 0,
    }
    save(f"{engine_name}.json", data)
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--engine", choices=("quality", "tesseract", "paddle", "both"), default="quality"
    )
    p.add_argument("--tesseract-language", default="eng")
    p.add_argument("--paddle-language", default="en")
    p.add_argument("--paddle-version", default="PP-OCRv5")
    p.add_argument("--paddle-variant", choices=("mobile", "server"), default="mobile")
    args = p.parse_args()
    samples = load_dev()
    if args.engine == "quality":
        r = quality_experiment(samples)
        print(json.dumps(r["policy_comparison"], indent=2))
    else:
        names = ("tesseract", "paddle") if args.engine == "both" else (args.engine,)
        for name in names:
            run_engine(
                name,
                samples,
                args.tesseract_language,
                args.paddle_language,
                args.paddle_version,
                args.paddle_variant,
            )
