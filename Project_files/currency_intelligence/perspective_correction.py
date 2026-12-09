"""Perspective correction and legacy-coordinate normalization."""

import cv2
import numpy as np

from .config import CVConfig, DEFAULT_CONFIG


def order_points(points: np.ndarray) -> np.ndarray:
    points = points.astype(np.float32)
    sums = points.sum(axis=1)
    differences = points[:, 0] - points[:, 1]
    return np.array(
        [
            points[np.argmin(sums)],
            points[np.argmax(differences)],
            points[np.argmax(sums)],
            points[np.argmin(differences)],
        ],
        dtype=np.float32,
    )


def correct_perspective(
    image: np.ndarray,
    boundary: np.ndarray,
    config: CVConfig = DEFAULT_CONFIG,
) -> np.ndarray:
    if boundary is None or len(boundary) != 4:
        return cv2.resize(
            image,
            (config.legacy_width, config.legacy_height),
            interpolation=cv2.INTER_AREA,
        )
    ordered = order_points(boundary)
    destination = np.array(
        [
            [0, 0],
            [config.legacy_width - 1, 0],
            [config.legacy_width - 1, config.legacy_height - 1],
            [0, config.legacy_height - 1],
        ],
        dtype=np.float32,
    )
    matrix = cv2.getPerspectiveTransform(ordered, destination)
    corrected = cv2.warpPerspective(
        image,
        matrix,
        (config.legacy_width, config.legacy_height),
        flags=cv2.INTER_AREA,
    )
    return corrected
