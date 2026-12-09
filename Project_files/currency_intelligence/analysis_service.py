"""Unified independent analysis service."""

import logging
import time
from pathlib import Path

import numpy as np

from .bleed_line_detection import analyze_bleed_lines
from .config import CVConfig, DEFAULT_CONFIG, default_template_root
from .exceptions import InvalidImageError
from .models import CurrencyAnalysisResult
from .note_detection import detect_note_boundary
from .number_panel_detection import analyze_number_panel
from .perspective_correction import correct_perspective
from .preprocessing import decode_image, preprocess_image
from .ssim_analysis import analyze_feature_templates
from .verification import generate_final_assessment

LOGGER = logging.getLogger(__name__)


def analyze_currency(
    image,
    config: CVConfig = DEFAULT_CONFIG,
    template_root: str | Path | None = None,
    denomination: str = "500",
) -> CurrencyAnalysisResult:
    """Analyze a ₹500 image without Tkinter, Matplotlib or desktop state."""
    start = time.perf_counter()
    try:
        decoded = decode_image(image)
        original, gray, quality = preprocess_image(decoded, config)
        boundary, localized = detect_note_boundary(original)
        normalized = correct_perspective(original, boundary if localized else None, config)

        root = (
            Path(template_root)
            if template_root is not None
            else default_template_root()
        )
        features = analyze_feature_templates(normalized, root, config)
        features.extend(analyze_bleed_lines(normalized, config))
        features.append(analyze_number_panel(normalized, config))

        overall, passed_count, failure_reason = generate_final_assessment(
            features,
            quality.is_acceptable,
            config,
        )
        LOGGER.info(
            "Currency analysis completed in %.3f seconds: %s",
            time.perf_counter() - start,
            overall,
        )
        return CurrencyAnalysisResult(
            denomination=denomination,
            overall_assessment=overall,
            detected_feature_count=passed_count,
            processing_status="COMPLETED",
            quality=quality,
            features=features,
            failure_reason=failure_reason,
        )
    except InvalidImageError:
        raise
    except Exception as exc:
        LOGGER.exception("Unexpected currency analysis failure")
        raise InvalidImageError("Currency analysis could not complete.") from exc
