"""Seven-template SSIM feature analysis."""

from pathlib import Path

import cv2
import numpy as np
from skimage.metrics import structural_similarity

from .config import CVConfig, DEFAULT_CONFIG
from .feature_matching import compute_orb
from .models import FeatureResult


def calculate_ssim(template: np.ndarray, query: np.ndarray) -> float:
    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY) if template.ndim == 3 else template
    query_gray = cv2.cvtColor(query, cv2.COLOR_BGR2GRAY) if query.ndim == 3 else query
    height = min(template_gray.shape[0], query_gray.shape[0])
    width = min(template_gray.shape[1], query_gray.shape[1])
    if height < 7 or width < 7:
        raise ValueError("Extracted regions are too small for SSIM.")
    template_resized = cv2.resize(template_gray, (width, height), interpolation=cv2.INTER_AREA)
    query_resized = cv2.resize(query_gray, (width, height), interpolation=cv2.INTER_AREA)
    return float(structural_similarity(template_resized, query_resized))


def analyze_feature_templates(
    normalized_image: np.ndarray,
    template_root: Path,
    config: CVConfig = DEFAULT_CONFIG,
) -> list[FeatureResult]:
    blurred = cv2.GaussianBlur(normalized_image, (5, 5), 0)
    gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
    results = []

    for feature_index in range(7):
        scores: list[float] = []
        extracted_best: np.ndarray | None = None
        maximum_score = -1.0
        failures = []
        feature_folder = template_root / f"Feature {feature_index + 1}"

        if not feature_folder.is_dir():
            results.append(
                FeatureResult(
                    feature_name=f"Feature {feature_index + 1}",
                    feature_id=f"feature_{feature_index + 1}",
                    detection_status="INCONCLUSIVE",
                    explanation="Reference template folder is unavailable.",
                    failure_reason=f"Missing template folder: {feature_folder}",
                )
            )
            continue

        search_area = config.search_areas[feature_index]
        search_mask = gray.copy()
        search_mask[:, : search_area[0]] = 0
        search_mask[:, search_area[1] :] = 0
        search_mask[: search_area[2], :] = 0
        search_mask[search_area[3] :, :] = 0

        for template_number in range(1, 7):
            template_path = feature_folder / f"{template_number}.jpg"
            if not template_path.is_file():
                failures.append(f"Missing template {template_path.name}")
                continue
            template = cv2.imread(str(template_path), cv2.IMREAD_COLOR)
            if template is None:
                failures.append(f"Unreadable template {template_path.name}")
                continue

            template_blurred = cv2.GaussianBlur(template, (5, 5), 0)
            match = compute_orb(template_blurred, search_mask, config)
            if match.polygon is None:
                failures.append(match.failure_reason or "Feature match failed")
                continue

            x, y, width, height = cv2.boundingRect(match.polygon)
            feature_area = width * height
            min_area, max_area = config.feature_area_limits[feature_index]
            if feature_area < min_area or feature_area > max_area:
                if match.destination_points is not None:
                    x, y, width, height = cv2.boundingRect(match.destination_points)
                    feature_area = width * height
            if feature_area < min_area or feature_area > max_area:
                failures.append("Detected region area outside legacy limits")
                continue

            crop = blurred[max(0, y): y + height, max(0, x): x + width]
            if crop.size == 0:
                failures.append("Extracted feature is empty")
                continue
            try:
                score = calculate_ssim(template_blurred, crop)
            except (cv2.error, ValueError) as exc:
                failures.append(str(exc))
                continue
            scores.append(score)
            if score > maximum_score:
                maximum_score = score
                extracted_best = crop.copy()

        if scores:
            average_score = float(np.mean(scores))
            maximum_score = float(maximum_score)
            minimum = config.ssim_minimums[feature_index]
            passed = average_score >= minimum or maximum_score >= config.maximum_ssim_override
            status = "PASS" if passed else "POTENTIAL_MISMATCH"
            reason = (
                f"Average SSIM {average_score:.3f}; maximum SSIM "
                f"{maximum_score:.3f}."
            )
            results.append(
                FeatureResult(
                    feature_name=f"Feature {feature_index + 1}",
                    feature_id=f"feature_{feature_index + 1}",
                    detection_status=status,
                    average_ssim=average_score,
                    maximum_ssim=maximum_score,
                    extracted_image=extracted_best,
                    explanation=reason,
                    failure_reason="; ".join(failures) if failures else None,
                )
            )
        else:
            results.append(
                FeatureResult(
                    feature_name=f"Feature {feature_index + 1}",
                    feature_id=f"feature_{feature_index + 1}",
                    detection_status="INCONCLUSIVE",
                    explanation="No valid SSIM comparisons were available.",
                    failure_reason="; ".join(failures) or "No valid template matches",
                )
            )
    return results
