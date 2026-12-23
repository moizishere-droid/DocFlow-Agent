"""Independent engine smoke tests using only a synthetic line, not benchmark documents."""

import argparse
import importlib.metadata
import json
import os

from app.core.ocr import PaddleOCRCandidate, TesseractOCR
from eval.ocr_dev_data import ROOT


def configure_benchmark_cache():
    """Keep model/cache downloads within ignored workspace data for this process only."""
    cache = ROOT / "data/ocr_cache"
    home = cache / "home"
    home.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        # PaddlePaddle 3.0.0 creates its dataset cache using expanduser('~').
        os.environ["USERPROFILE"] = str(home)
    os.environ.setdefault("PADDLE_PDX_CACHE_HOME", str(cache / "paddlex"))
    os.environ.setdefault("HF_HOME", str(cache / "hf"))


def smoke_engines(names):
    from PIL import Image, ImageDraw, ImageFont

    configure_benchmark_cache()
    image = Image.new("RGB", (650, 300), "white")
    font = ImageFont.load_default(size=38)
    ImageDraw.Draw(image).text((30, 50), "TOTAL PKR 123.50", fill="black", font=font)
    result = {}
    for name in names:
        try:
            if name == "paddle":
                paddle_version = importlib.metadata.version("paddleocr")
                paddlex_version = importlib.metadata.version("paddlex")
                if (paddle_version, paddlex_version) != ("3.0.3", "3.0.3"):
                    raise RuntimeError(
                        f"Candidate needs PaddleOCR/PaddleX 3.0.3/3.0.3; found {paddle_version}/{paddlex_version}"
                    )
                engine = PaddleOCRCandidate()
            else:
                engine = TesseractOCR()
            metadata = engine.metadata()
            output = engine.recognize(image)
            normalized = " ".join(output.text.split()).upper()
            passed = "TOTAL" in normalized and "PKR" in normalized and "123.50" in normalized
            result[name] = {
                "status": "pass" if passed else "failed_recognition",
                "metadata": metadata,
                "synthetic_text": output.text,
                "lines_with_boxes": sum(line.box is not None for line in output.lines),
            }
        except Exception as exc:
            result[name] = {
                "status": "blocked",
                "error_type": type(exc).__name__,
                "message": str(exc),
            }
        print(name, result[name]["status"], flush=True)
    directory = ROOT / "eval/results/phase03"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "smoke.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=("both", "tesseract", "paddle"), default="both")
    args = parser.parse_args()
    names = ("tesseract", "paddle") if args.engine == "both" else (args.engine,)
    result = smoke_engines(names)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if all(r["status"] == "pass" for r in result.values()) else 1)
