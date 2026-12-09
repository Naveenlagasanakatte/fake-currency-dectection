"""Legacy number-panel character-like region detection."""

import cv2
import numpy as np

from .config import CVConfig, DEFAULT_CONFIG
from .models import FeatureResult


def analyze_number_panel(
    normalized_image: np.ndarray,
    config: CVConfig = DEFAULT_CONFIG,
) -> FeatureResult:
    x1, y1, x2, y2 = config.number_panel_crop
    height, width = normalized_image.shape[:2]
    if x1 >= width or y1 >= height:
        return FeatureResult(
            feature_name="Currency number panel",
            feature_id="feature_10",
            detection_status="INCONCLUSIVE",
            explanation="The number-panel region could not be validated.",
            failure_reason="Crop region is outside the normalized image",
        )

    crop = normalized_image[y1:min(y2, height), x1:min(x2, width)]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    passing_images = []
    maximum_count = 0
    detected_thresholds = []

    for threshold_value in range(
        config.number_panel_threshold_start,
        config.number_panel_threshold_end,
        config.number_panel_threshold_step,
    ):
        _, thresholded = cv2.threshold(
            gray,
            threshold_value,
            255,
            cv2.THRESH_BINARY,
        )
        image = cv2.bitwise_and(gray, gray, mask=thresholded)
        try:
            contours, _ = cv2.findContours(
                image,
                cv2.RETR_TREE,
                cv2.CHAIN_APPROX_NONE,
            )
        except cv2.error:
            continue

        rectangles = []
        panel_height = image.shape[0]
        for contour in contours:
            x, y, rectangle_width, rectangle_height = cv2.boundingRect(contour)
            if x == 0:
                continue
            if rectangle_width * rectangle_height > config.number_panel_min_area:
                rectangles.append((x, y, rectangle_width, rectangle_height))

        rectangles.sort()
        filtered = []
        for index, rectangle in enumerate(rectangles):
            x, y, rectangle_width, rectangle_height = rectangle
            contained = False
            for other_index, other in enumerate(rectangles):
                if other_index == index:
                    continue
                ox, oy, ow, oh = other
                if x <= ox and y <= oy and x + rectangle_width >= ox + ow and y + rectangle_height >= oy + oh:
                    contained = True
                    break
            if contained:
                continue
            if panel_height - (y + rectangle_height) <= config.number_panel_bottom_margin:
                if rectangle_height >= config.number_panel_min_height:
                    filtered.append(rectangle)

        count = len(filtered)
        maximum_count = max(maximum_count, count)
        if count == 9:
            annotated = crop.copy()
            for x, y, rectangle_width, rectangle_height in filtered:
                cv2.rectangle(
                    annotated,
                    (x, y),
                    (x + rectangle_width, y + rectangle_height),
                    (0, 0, 255),
                    1,
                )
            passing_images.append(annotated)
            detected_thresholds.append(threshold_value)

    if not passing_images:
        status = "INCONCLUSIVE" if maximum_count == 0 else "POTENTIAL_MISMATCH"
        return FeatureResult(
            feature_name="Currency number panel",
            feature_id="feature_10",
            detection_status=status,
            extracted_image=crop,
            explanation=f"Nine character-like regions were not detected; maximum count was {maximum_count}.",
            failure_reason="No threshold produced nine character-like regions",
            measured_value=float(maximum_count),
        )

    best_image = passing_images[min(len(passing_images) - 1, 2)]
    return FeatureResult(
        feature_name="Currency number panel",
        feature_id="feature_10",
        detection_status="PASS",
        extracted_image=best_image,
        explanation="Nine character-like regions were detected at one or more thresholds.",
        measured_value=9.0,
    )
