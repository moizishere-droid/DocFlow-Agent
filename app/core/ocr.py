"""Local OCR adapters and the development-selected bounded OCR policy."""

import csv
import hashlib
import io
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from app.core.document_quality import QualityDecision, assess_quality, measure_image

# SHA-256 of the exact benchmarked local mobile weights/configuration.
MOBILE_MODEL_SHA256 = {
    "PP-OCRv5_mobile_det": {
        "inference.json": "05feef1acb00aa4cd7362b15f7f501fc4f99d7b1fa73c1c871e0c7b1504b0f5c",
        "inference.pdiparams": "afa1820cb16c1fd0dad589d0f8b389139061c1ef6d68019685fd07be997dda5b",
        "inference.yml": "98069072e1b6b37d727fd9d9f11725faa46d6ea0de012f2ed26caea011c37699",
    },
    "PP-OCRv5_mobile_rec": {
        "inference.json": "24587345250c7332d0fc6f9a44e794d078cdaeb64c302fef906f325619de2569",
        "inference.pdiparams": "2460da90875937c94db97eba74ae3d9e5d4c4c57c42f1f41531c09a26bcc771a",
        "inference.yml": "5dfeb2777f6d0db8177d8128a8acfcf6e6276dc4ac73ea3bf0dc06d6a5e85d8e",
    },
}


def verify_model_fingerprints(model: Path, expected: dict[str, str]) -> None:
    for filename, digest in expected.items():
        with (model / filename).open("rb") as handle:
            actual = hashlib.file_digest(handle, "sha256").hexdigest()
        if actual != digest:
            raise RuntimeError(f"Local OCR model fingerprint mismatch: {model.name}/{filename}")


@dataclass(frozen=True)
class OCRLine:
    id: str
    text: str
    box: tuple[int, int, int, int] | None
    confidence: float | None = None


@dataclass(frozen=True)
class OCRResult:
    engine: str
    lines: tuple[OCRLine, ...]

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)


def valid_box(box, width: int, height: int):
    """Do not fabricate or clip coordinates that do not match the processed image."""
    try:
        x1, y1, x2, y2 = (int(v) for v in box)
    except (ValueError, TypeError, OverflowError):
        return None
    if 0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height:
        return (x1, y1, x2, y2)
    return None


def parse_tesseract(tsv: str, size: tuple[int, int]) -> OCRResult:
    groups = {}
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t"):
        if row.get("level") != "5" or not row.get("text", "").strip():
            continue
        key = tuple(row[k] for k in ("page_num", "block_num", "par_num", "line_num"))
        x, y, w, h = (int(row[k]) for k in ("left", "top", "width", "height"))
        groups.setdefault(key, []).append((row["text"], (x, y, x + w, y + h), float(row["conf"])))
    lines = []
    for words in groups.values():
        boxes = [valid_box(w[1], *size) for w in words]
        box = None
        if all(b is not None for b in boxes):
            box = (
                min(b[0] for b in boxes),
                min(b[1] for b in boxes),
                max(b[2] for b in boxes),
                max(b[3] for b in boxes),
            )
        scores = [w[2] for w in words if w[2] >= 0]
        lines.append(
            OCRLine(
                str(len(lines) + 1),
                " ".join(w[0] for w in words),
                box,
                sum(scores) / len(scores) / 100 if scores else None,
            )
        )
    return OCRResult("tesseract", tuple(lines))


class TesseractOCR:
    def __init__(self, language: str = "eng", executable: str | None = None):
        self.executable = (
            executable or os.environ.get("DOCFLOW_TESSERACT_EXE") or shutil.which("tesseract")
        )
        if not self.executable and os.name == "nt":
            installed = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
            if installed.is_file():
                self.executable = str(installed)
        if not self.executable:
            raise RuntimeError(
                "Tesseract executable not found; set DOCFLOW_TESSERACT_EXE to its verified path"
            )
        self.language = language

    def metadata(self):
        version = subprocess.run(
            [self.executable, "--version"], check=True, capture_output=True, text=True, timeout=15
        )
        languages = subprocess.run(
            [self.executable, "--list-langs"],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        return {
            "version": version.stdout.splitlines()[0],
            "language": self.language,
            "available_languages": languages.stdout.splitlines()[1:],
            "psm": 6,
            "oem": 1,
        }

    def recognize(self, image):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.png"
            image.save(path)
            env = dict(os.environ, OMP_THREAD_LIMIT="4")
            result = subprocess.run(
                [
                    self.executable,
                    str(path),
                    "stdout",
                    "--oem",
                    "1",
                    "--psm",
                    "6",
                    "-l",
                    self.language,
                    "tsv",
                ],
                capture_output=True,
                check=True,
                timeout=60,
                env=env,
            )
        return parse_tesseract(result.stdout.decode("utf-8"), image.size)


def parse_paddle(result, size: tuple[int, int]) -> OCRResult:
    texts, boxes, scores = result["rec_texts"], result["rec_boxes"], result["rec_scores"]
    if not len(texts) == len(boxes) == len(scores):
        raise ValueError("Inconsistent PaddleOCR result")
    return OCRResult(
        "paddle",
        tuple(
            OCRLine(str(i + 1), str(t), valid_box(b, *size), float(s))
            for i, (t, b, s) in enumerate(zip(texts, boxes, scores))
            if str(t).strip()
        ),
    )


class PaddleOCRCandidate:
    def __init__(
        self,
        language: str = "en",
        version: str = "PP-OCRv5",
        model_variant: str = "mobile",
        enable_mkldnn: bool = True,
    ):
        import importlib.metadata

        self.parameters = {
            "device": "cpu",
            "use_doc_orientation_classify": False,
            "use_doc_unwarping": False,
            "use_textline_orientation": False,
            "enable_mkldnn": enable_mkldnn,
            "cpu_threads": 4,
        }
        if model_variant == "mobile":
            if (language, version) != ("en", "PP-OCRv5"):
                raise ValueError("The fixed mobile candidate uses PP-OCRv5 general models")
            self.parameters.update(
                text_detection_model_name="PP-OCRv5_mobile_det",
                text_recognition_model_name="PP-OCRv5_mobile_rec",
            )
        elif model_variant == "server":
            self.parameters.update(lang=language, ocr_version=version)
        else:
            raise ValueError("Unknown Paddle model variant")
        # Explicit local model directories are necessary for reproducibility and offline use.
        # Do not invoke a remote registry/download implicitly on service startup.
        root = Path(
            os.environ.get(
                "DOCFLOW_OCR_MODEL_DIR",
                str(Path(__file__).resolve().parents[2] / "data/ocr_cache/paddlex/official_models"),
            )
        )
        if model_variant == "mobile":
            detector = root / "PP-OCRv5_mobile_det"
            recognizer = root / "PP-OCRv5_mobile_rec"
        else:
            if (language, version) != ("en", "PP-OCRv5"):
                raise ValueError("Only the locally verified PP-OCRv5 model families are configured")
            detector = root / "PP-OCRv5_server_det"
            recognizer = root / "PP-OCRv5_server_rec"
        for model in (detector, recognizer):
            if not all(
                (model / f).is_file()
                for f in ("inference.json", "inference.pdiparams", "inference.yml")
            ):
                raise RuntimeError(
                    f"Missing local OCR model: {model.name}. Restore the verified model artifacts before inference."
                )
            if model_variant == "mobile":
                verify_model_fingerprints(model, MOBILE_MODEL_SHA256[model.name])
        from paddleocr import PaddleOCR

        self.engine = PaddleOCR(
            **self.parameters,
            text_detection_model_dir=str(detector),
            text_recognition_model_dir=str(recognizer),
        )
        self.versions = {
            p: importlib.metadata.version(p) for p in ("paddleocr", "paddlepaddle", "paddlex")
        }

    def metadata(self):
        return {**self.versions, **self.parameters}

    def recognize(self, image):
        import numpy as np

        # PaddleOCR accepts a BGR ndarray; geometric transforms are disabled.
        bgr = np.asarray(image.convert("RGB"))[:, :, ::-1].copy()
        results = list(self.engine.predict(bgr))
        if len(results) != 1:
            raise ValueError("Expected one OCR result for one image")
        return parse_paddle(results[0], image.size)


def preprocess(image, variant: str):
    from PIL import ImageFilter, ImageOps

    if variant == "original":
        return image.convert("RGB")
    gray = image.convert("L")
    if variant == "gray":
        return gray.convert("RGB")
    if variant == "contrast":
        return ImageOps.autocontrast(gray).convert("RGB")
    if variant == "denoise":
        return gray.filter(ImageFilter.MedianFilter(3)).convert("RGB")
    if variant == "resize":
        return gray.resize((gray.width * 2, gray.height * 2)).convert("RGB")
    raise ValueError("Unknown preprocessing variant")


def screen_and_recognize(image, engine) -> tuple[QualityDecision, OCRResult | None]:
    """Screen a safely decoded/limited image; never invoke OCR for clear re-upload cases.

    Engine errors propagate distinctly. Borderline quality does not block OCR.
    For retained attempts use recognize_with_bounded_retry. No LLM dependency.
    """
    decision = assess_quality(measure_image(image))
    if decision.status == "reupload":
        return decision, None
    from PIL import ImageOps

    return decision, engine.recognize(ImageOps.exif_transpose(image).convert("RGB"))


def create_selected_ocr() -> PaddleOCRCandidate:
    """Fixed Phase 03 dev winner; requires verified local model weights."""
    return PaddleOCRCandidate(model_variant="mobile", enable_mkldnn=True)


@dataclass(frozen=True)
class OCRAttempt:
    number: int
    variant: str
    source_size: tuple[int, int]
    processed_size: tuple[int, int]
    result: OCRResult | None
    error_type: str | None = None

    @property
    def status(self) -> str:
        if self.error_type:
            return "engine_failure"
        return "ok" if self.result and self.result.text.strip() else "empty"


@dataclass(frozen=True)
class OCRRun:
    quality: QualityDecision
    initial: OCRAttempt | None = None
    retry: OCRAttempt | None = None


def recognize_with_bounded_retry(
    image, engine, *, retry_if: Callable[[OCRAttempt], bool] | None = None
) -> OCRRun:
    """Screen a safely decoded image, preserve original and at most one resize attempt.

    Caller must enforce source and 2x retry pixel limits before calling, and persist
    its retry budget. The optional callback checks missing required source evidence;
    it must not use ground truth or LLM confidence in production. Engine failures
    are distinct from physical re-upload and need orchestration-level recovery.
    Boxes always refer to processed_size, not original source coordinates.
    """
    decision = assess_quality(measure_image(image))
    if decision.status == "reupload":
        return OCRRun(decision)
    from PIL import ImageOps

    source = ImageOps.exif_transpose(image)

    def attempt(number: int, variant: str) -> OCRAttempt:
        processed = preprocess(source, variant)
        try:
            result = engine.recognize(processed)
        except Exception as exc:
            return OCRAttempt(
                number, variant, source.size, processed.size, None, type(exc).__name__
            )
        return OCRAttempt(number, variant, source.size, processed.size, result)

    initial = attempt(1, "original")
    retry = None
    if initial.error_type is None and retry_if is not None and retry_if(initial):
        retry = attempt(2, "resize")
    return OCRRun(decision, initial, retry)
