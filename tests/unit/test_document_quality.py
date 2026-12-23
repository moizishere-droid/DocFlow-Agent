"""Pure policies run without optional image dependencies; integration runs when available."""

import importlib.util
import unittest

from app.core.document_quality import ImageMetrics, assess_quality, measure_image


class QualityTests(unittest.TestCase):
    def test_small_unusable(self):
        self.assertEqual(
            assess_quality(ImageMetrics(80, 56, 1300, 16, 83, 250)).reason, "resolution_too_low"
        )

    def test_severe_blur_and_low_contrast(self):
        self.assertEqual(
            assess_quality(ImageMetrics(1000, 720, 0.28, 9.9, 33, 250)).reason, "severe_blur"
        )
        self.assertEqual(
            assess_quality(ImageMetrics(1000, 720, 0.84, 0.67, 5, 254)).reason,
            "insufficient_contrast",
        )

    def test_sparse_receipt_not_rejected(self):
        # Low percentile contrast alone does not mean a sparse receipt is unreadable.
        self.assertNotEqual(
            assess_quality(ImageMetrics(1000, 720, 706, 18.5, 0, 253)).status, "reupload"
        )

    def test_borderline_continues_to_local_ocr(self):
        self.assertEqual(
            assess_quality(ImageMetrics(650, 950, 100, 17, 105, 251)).status, "borderline"
        )

    @unittest.skipUnless(
        importlib.util.find_spec("PIL") and importlib.util.find_spec("numpy"),
        "optional local image dependencies not installed",
    )
    def test_measure_uniform_image(self):
        from PIL import Image

        result = measure_image(Image.new("RGB", (200, 300), "white"))
        self.assertEqual(result.laplacian_variance, 0)
        self.assertEqual(assess_quality(result).status, "reupload")
