"""Save annotated analysis images without desktop UI dependencies."""

from pathlib import Path

import cv2
import numpy as np

from .models import CurrencyAnalysisResult


def draw_analysis(
    original_image: np.ndarray,
    normalized_image: np.ndarray,
    boundary: np.ndarray,
    result: CurrencyAnalysisResult,
    output_path: str | Path,
) -> Path:
    annotated = original_image.copy()
    if boundary is not None and len(boundary) == 4:
        cv2.polylines(
            annotated,
            [np.int32(boundary).reshape((-1, 1, 2))],
            True,
            (255, 0, 0),
            3,
        )
    cv2.rectangle(
        annotated,
        (12, 12),
        (min(annotated.shape[1] - 1, 440), 52),
        (22, 34, 54),
        -1,
    )
    cv2.putText(
        annotated,
        f"{result.overall_assessment}",
        (22, 42),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), annotated)

    extracted_dir = path.parent / f"{path.stem}_features"
    extracted_dir.mkdir(parents=True, exist_ok=True)
    for feature in result.features:
        if feature.extracted_image is not None:
            cv2.imwrite(
                str(extracted_dir / f"{feature.feature_id}.jpg"),
                feature.extracted_image,
            )
    return path
