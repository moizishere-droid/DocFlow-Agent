"""Separate, small dev-only process-tree RSS measurement for deployment planning."""

import argparse
import io
import statistics
import threading
import time

from app.core.ocr import PaddleOCRCandidate, TesseractOCR
from eval.ocr_dev_data import load_dev
from eval.ocr_experiment import save
from eval.ocr_preflight import configure_benchmark_cache


def profile(engine_name):
    import psutil
    from PIL import Image, ImageOps

    samples = load_dev()
    chosen = [
        s for cohort in ("pk", "intl") for s in [x for x in samples if x.cohort == cohort][:4]
    ]
    assert len(chosen) == 8
    process = psutil.Process()

    def rss():
        total = 0
        for child in [process, *process.children(recursive=True)]:
            try:
                total += child.memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return total / (1024 * 1024)

    baseline = rss()
    observed = [baseline]
    stop = threading.Event()

    def poll():
        while not stop.wait(0.05):
            observed.append(rss())

    worker = threading.Thread(target=poll, daemon=True)
    worker.start()
    try:
        if engine_name == "paddle":
            configure_benchmark_cache()
        started = time.perf_counter()
        engine = TesseractOCR() if engine_name == "tesseract" else PaddleOCRCandidate()
        setup = (time.perf_counter() - started) * 1000
        with Image.open(io.BytesIO(chosen[0].image)) as image:
            engine.recognize(ImageOps.exif_transpose(image).convert("RGB"))
        latency = []
        nonempty = 0
        for s in chosen:
            with Image.open(io.BytesIO(s.image)) as image:
                started = time.perf_counter()
                result = engine.recognize(ImageOps.exif_transpose(image).convert("RGB"))
                latency.append((time.perf_counter() - started) * 1000)
                nonempty += bool(result.text.strip())
        data = {
            "engine": engine_name,
            "configuration": engine.metadata(),
            "cases": len(chosen),
            "nonempty": nonempty,
            "baseline_tree_rss_mib": baseline,
            "observed_peak_tree_rss_mib": max(observed + [rss()]),
            "rss_samples": len(observed),
            "sample_interval_seconds": 0.05,
            "initialization_ms": setup,
            "median_ocr_ms": statistics.median(latency),
            "psutil": psutil.__version__,
            "scope": "fresh process including dev loader, model initialization and child processes; sampled RSS may double-count shared pages and miss short peaks; not AWS sizing",
            "paid_calls": 0,
        }
        save(f"{engine_name}_profile.json", data)
        print(data, flush=True)
    finally:
        stop.set()
        worker.join(timeout=1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=("tesseract", "paddle"), required=True)
    profile(parser.parse_args().engine)
