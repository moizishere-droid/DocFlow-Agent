"""OCR adapter parsing and benchmark scoring; no live engines required."""

import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app.core.document_quality import ImageMetrics
from app.core.ocr import (
    OCRLine,
    OCRResult,
    TesseractOCR,
    create_selected_ocr,
    parse_paddle,
    parse_tesseract,
    recognize_with_bounded_retry,
    screen_and_recognize,
    valid_box,
    verify_model_fingerprints,
)
from eval.ocr_dev_data import Sample
from eval.ocr_experiment import distance, score


class OCRContractTests(unittest.TestCase):
    def test_model_fingerprint_rejects_changed_weights(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory)
            path = model / "inference.json"
            path.write_bytes(b"verified")
            expected = {path.name: hashlib.sha256(b"verified").hexdigest()}
            verify_model_fingerprints(model, expected)
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(RuntimeError, "fingerprint mismatch"):
                verify_model_fingerprints(model, expected)

    def test_selected_engine_is_fixed_mobile(self):
        with patch("app.core.ocr.PaddleOCRCandidate") as candidate:
            self.assertIs(create_selected_ocr(), candidate.return_value)
        candidate.assert_called_once_with(model_variant="mobile", enable_mkldnn=True)

    def test_retry_retains_original_and_processed_coordinates(self):
        from PIL import Image

        engine = Mock()
        initial = OCRResult("paddle", (OCRLine("1", "Total", (1, 1, 4, 4)),))
        retry = OCRResult("paddle", (OCRLine("1", "Total 12", (2, 2, 8, 8)),))
        engine.recognize.side_effect = [initial, retry]
        should_retry = Mock(return_value=True)
        with patch(
            "app.core.ocr.measure_image", return_value=ImageMetrics(650, 950, 150, 20, 100, 220)
        ):
            run = recognize_with_bounded_retry(
                Image.new("RGB", (650, 950)), engine, retry_if=should_retry
            )
        self.assertIs(run.initial.result, initial)
        self.assertIs(run.retry.result, retry)
        self.assertEqual(run.retry.source_size, (650, 950))
        self.assertEqual(run.retry.processed_size, (1300, 1900))
        self.assertEqual(run.retry.variant, "resize")
        self.assertEqual(engine.recognize.call_count, 2)
        should_retry.assert_called_once_with(run.initial)

    def test_retry_not_automatic_and_hard_screen_never_calls_ocr(self):
        from PIL import Image

        engine = Mock()
        engine.recognize.return_value = OCRResult("paddle", ())
        with patch(
            "app.core.ocr.measure_image", return_value=ImageMetrics(650, 950, 150, 20, 100, 220)
        ):
            run = recognize_with_bounded_retry(Image.new("RGB", (650, 950)), engine)
        self.assertEqual(run.initial.status, "empty")
        self.assertIsNone(run.retry)
        engine.recognize.assert_called_once()
        engine.reset_mock()
        with patch(
            "app.core.ocr.measure_image", return_value=ImageMetrics(80, 56, 1300, 16, 83, 250)
        ):
            run = recognize_with_bounded_retry(object(), engine, retry_if=lambda _: True)
        self.assertEqual(run.quality.status, "reupload")
        self.assertIsNone(run.initial)
        engine.recognize.assert_not_called()

    def test_engine_failure_does_not_become_reupload_or_discard_original(self):
        from PIL import Image

        engine = Mock()
        initial = OCRResult("paddle", (OCRLine("1", "Total", None),))
        engine.recognize.side_effect = [initial, RuntimeError("private details"), TimeoutError()]
        with patch(
            "app.core.ocr.measure_image", return_value=ImageMetrics(650, 950, 150, 20, 100, 220)
        ):
            image = Image.new("RGB", (650, 950))
            run = recognize_with_bounded_retry(image, engine, retry_if=lambda _: True)
            self.assertIs(run.initial.result, initial)
            self.assertEqual(run.retry.error_type, "RuntimeError")
            self.assertEqual(run.retry.status, "engine_failure")
            run = recognize_with_bounded_retry(image, engine, retry_if=lambda _: True)
            self.assertEqual(run.initial.error_type, "TimeoutError")
            self.assertIsNone(run.retry)
        self.assertEqual(run.quality.status, "continue")
        self.assertEqual(engine.recognize.call_count, 3)

    def test_edit_distance(self):
        self.assertEqual(distance("123.50", "128.50"), 1)
        self.assertEqual(distance(["a", "b"], ["a"]), 1)

    def test_pk_words_unscoreable_and_missing_currency(self):
        s = Sample(
            "synthetic",
            "pk",
            "example",
            b"",
            "SampleStore\nTotal:123.50",
            {"vendor": "Sample Store", "total": "123.50", "currency": "PKR"},
        )
        result = score(s, "Sample Store\nTotal:123.50")
        self.assertEqual(result["cer_counts"][0], 0)
        self.assertIsNone(result["wer_counts"])
        self.assertEqual(result["evidence_hits"], {"vendor": 1, "total": 1})
        self.assertEqual(score(s, "Sample Store\nTotal:1123.50")["evidence_hits"]["total"], 0)

    def test_paddle_exact_text_and_invalid_coordinates(self):
        result = parse_paddle(
            {
                "rec_texts": ["PKR 123.50", "Other"],
                "rec_scores": [0.9, 0.7],
                "rec_boxes": [[10, 20, 70, 40], [0, 0, 500, 100]],
            },
            (100, 100),
        )
        self.assertEqual(result.text, "PKR 123.50\nOther")
        self.assertEqual(result.lines[0].box, (10, 20, 70, 40))
        self.assertIsNone(result.lines[1].box)
        self.assertIsNone(valid_box([3, 2, 1, 4], 100, 100))

    def test_tesseract_words_to_line(self):
        tsv = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n5\t1\t1\t1\t1\t1\t10\t20\t15\t12\t92\tTOTAL\n5\t1\t1\t1\t1\t2\t30\t20\t20\t12\t81\t12.50\n"
        r = parse_tesseract(tsv, (100, 100))
        self.assertEqual(r.text, "TOTAL 12.50")
        self.assertEqual(r.lines[0].box, (10, 20, 50, 32))

    def test_unusable_input_does_not_invoke_engine(self):
        engine = Mock()
        with patch(
            "app.core.ocr.measure_image", return_value=ImageMetrics(80, 56, 1300, 16, 83, 250)
        ):
            decision, result = screen_and_recognize(object(), engine)
        self.assertEqual(decision.status, "reupload")
        self.assertIsNone(result)
        engine.recognize.assert_not_called()

    def test_tesseract_configured_executable(self):
        with patch.dict(os.environ, {"DOCFLOW_TESSERACT_EXE": "custom-tesseract.exe"}):
            self.assertEqual(TesseractOCR().executable, "custom-tesseract.exe")
            self.assertEqual(TesseractOCR(executable="explicit.exe").executable, "explicit.exe")

    def test_engine_failure_is_not_quality_rejection(self):
        from PIL import Image

        engine = Mock()
        engine.recognize.side_effect = RuntimeError("engine unavailable")
        with patch(
            "app.core.ocr.measure_image", return_value=ImageMetrics(650, 950, 150, 20, 100, 220)
        ):
            with self.assertRaisesRegex(RuntimeError, "engine unavailable"):
                screen_and_recognize(Image.new("RGB", (650, 950)), engine)
        engine.recognize.assert_called_once()

    def test_borderline_continues_to_ocr(self):
        from PIL import Image

        engine = Mock()
        with patch(
            "app.core.ocr.measure_image", return_value=ImageMetrics(650, 950, 100, 20, 100, 220)
        ):
            decision, result = screen_and_recognize(Image.new("RGB", (650, 950)), engine)
        self.assertEqual(decision.status, "borderline")
        self.assertIs(result, engine.recognize.return_value)
        engine.recognize.assert_called_once()
