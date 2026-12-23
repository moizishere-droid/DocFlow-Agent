"""Local image quality measurements and conservative, dev-calibrated screening.

Caller must authenticate, decode safely and enforce file/pixel limits first.
No document semantics, external services or approval decisions here.
"""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class ImageMetrics:
    width: int
    height: int
    laplacian_variance: float
    standard_deviation: float
    percentile_range: float
    mean_intensity: float


@dataclass(frozen=True)
class QualityThresholds:
    min_edge: int = 100
    low_contrast_std: float = 2.0
    low_contrast_range: float = 10.0
    blur_variance: float = 1.0
    blur_std: float = 15.0
    borderline_edge: int = 300
    borderline_variance: float = 120.0


@dataclass(frozen=True)
class QualityDecision:
    status: Literal["continue", "borderline", "reupload"]
    reason: str


def measure_image(image) -> ImageMetrics:
    """Native-pixel luminance; equivalent four-neighbour Laplacian without OpenCV."""
    import numpy as np
    from PIL import ImageOps

    gray = ImageOps.exif_transpose(image).convert("L")
    width, height = gray.size
    a = np.asarray(gray, dtype=np.float32)
    lap = a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:] - 4 * a[1:-1, 1:-1]
    return ImageMetrics(
        width,
        height,
        float(np.var(lap)) if lap.size else 0.0,
        float(np.std(a)),
        float(np.percentile(a, 99) - np.percentile(a, 1)),
        float(np.mean(a)),
    )


def assess_quality(m: ImageMetrics, t: QualityThresholds = QualityThresholds()) -> QualityDecision:
    if min(m.width, m.height) < t.min_edge:
        return QualityDecision("reupload", "resolution_too_low")
    if m.standard_deviation < t.low_contrast_std and m.percentile_range < t.low_contrast_range:
        # Also captures blank, heavily over- or under-exposed input. Brightness alone is unsafe.
        return QualityDecision("reupload", "insufficient_contrast")
    if m.laplacian_variance < t.blur_variance and m.standard_deviation < t.blur_std:
        return QualityDecision("reupload", "severe_blur")
    if min(m.width, m.height) < t.borderline_edge or m.laplacian_variance < t.borderline_variance:
        return QualityDecision("borderline", "local_ocr_check")
    return QualityDecision("continue", "no_clear_quality_blocker")
