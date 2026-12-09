"""Legacy left and right bleed-line detection."""

import cv2
import numpy as np

from .config import CVConfig, DEFAULT_CONFIG
from .models import FeatureResult


def count_bleed_lines(crop: np.ndarray, config: CVConfig = DEFAULT_CONFIG) -> tuple[float, np.ndarray]:
    if crop is None or crop.size == 0:
        return -1.0, np.zeros((1, 1), dtype=np.uint8)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    _, thresholded = cv2.threshold(gray, config.bleed_threshold, 255, cv2.THRESH_BINARY)
    counts = []
    for column_index in range(thresholded.shape[1]):
        column = thresholded[:, column_index]
        count = int(np.sum((column[:-1] == 255) & (column[1:] == 0)))
        if 0 < count < 10:
            counts.append(count)
    if not counts:
        return -1.0, thresholded
    return float(np.mean(counts)), thresholded


def analyze_bleed_lines(
    normalized_image: np.ndarray,
    config: CVConfig = DEFAULT_CONFIG,
) -> list[FeatureResult]:
    output = []
    for side, crop_bounds, feature_number in (
        ("Left", config.left_bleed_crop, 8),
        ("Right", config.right_bleed_crop, 9),
    ):
        x1, y1, x2, y2 = crop_bounds
        height, width = normalized_image.shape[:2]
        if x1 >= width or y1 >= height:
            output.append(
                FeatureResult(
                    feature_name=f"{side} bleed lines",
                    feature_id=f"feature_{feature_number}",
                    detection_status="INCONCLUSIVE",
                    explanation="The bleed-line region could not be validated.",
                    failure_reason="Crop region is outside the normalized image",
                )
            )
            continue
        crop = normalized_image[y1:min(y2, height), x1:min(x2, width)]
        average_count, thresholded = count_bleed_lines(crop, config)
        if average_count < 0:
            status = "INCONCLUSIVE"
            explanation = "No valid bleed-line columns were detected."
            failure_reason = "Bleed-line transition count unavailable"
        elif config.bleed_min_count <= average_count <= config.bleed_max_count:
            status = "PASS"
            explanation = (
                f"Average line-transition count {average_count:.2f} "
                "is within the legacy 4.7-5.6 range."
            )
            failure_reason = None
        else:
            status = "POTENTIAL_MISMATCH"
            explanation = f"Average line-transition count {average_count:.2f}."
            failure_reason = None
        output.append(
            FeatureResult(
                feature_name=f"{side} bleed lines",
                feature_id=f"feature_{feature_number}",
                detection_status=status,
                extracted_image=thresholded,
                explanation=explanation,
                failure_reason=failure_reason,
                measured_value=None if average_count < 0 else average_count,
            )
        )
    return output
