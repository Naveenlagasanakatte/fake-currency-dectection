"""ORB matching and homography extraction."""

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from .config import CVConfig, DEFAULT_CONFIG


@dataclass
class ORBMatchResult:
    polygon: Optional[np.ndarray]
    destination_points: Optional[np.ndarray]
    template_keypoints: list
    query_keypoints: list
    matches: list
    inlier_mask: Optional[np.ndarray] = None
    failure_reason: Optional[str] = None


def compute_orb(
    template: np.ndarray,
    query: np.ndarray,
    config: CVConfig = DEFAULT_CONFIG,
) -> ORBMatchResult:
    if template is None or query is None:
        return ORBMatchResult(None, None, [], [], [], failure_reason="Invalid template or query")
    if template.size == 0 or query.size == 0:
        return ORBMatchResult(None, None, [], [], [], failure_reason="Empty template or query")

    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY) if template.ndim == 3 else template
    query_gray = cv2.cvtColor(query, cv2.COLOR_BGR2GRAY) if query.ndim == 3 else query

    orb = cv2.ORB_create(
        nfeatures=config.orb_nfeatures,
        scaleFactor=config.orb_scale_factor,
        nlevels=config.orb_nlevels,
        edgeThreshold=config.orb_edge_threshold,
    )
    template_keypoints, template_descriptors = orb.detectAndCompute(template_gray, None)
    query_keypoints, query_descriptors = orb.detectAndCompute(query_gray, None)

    if template_descriptors is None or query_descriptors is None:
        return ORBMatchResult(
            None,
            None,
            template_keypoints,
            query_keypoints,
            [],
            failure_reason="ORB descriptors unavailable",
        )

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = sorted(matcher.match(template_descriptors, query_descriptors), key=lambda item: item.distance)
    if len(matches) < config.min_orb_matches:
        return ORBMatchResult(
            None,
            None,
            template_keypoints,
            query_keypoints,
            matches,
            failure_reason=f"Insufficient matches: found {len(matches)}",
        )

    source_points = np.float32(
        [template_keypoints[match.queryIdx].pt for match in matches]
    ).reshape(-1, 1, 2)
    destination_points = np.float32(
        [query_keypoints[match.trainIdx].pt for match in matches]
    ).reshape(-1, 1, 2)
    homography, inlier_mask = cv2.findHomography(
        source_points,
        destination_points,
        cv2.RANSAC,
        config.homography_ransac_threshold,
    )
    if homography is None:
        return ORBMatchResult(
            None,
            destination_points,
            template_keypoints,
            query_keypoints,
            matches,
            failure_reason="Homography could not be estimated",
        )

    height, width = template_gray.shape[:2]
    corners = np.float32(
        [[0, 0], [0, height - 1], [width - 1, height - 1], [width - 1, 0]]
    ).reshape(-1, 1, 2)
    polygon = cv2.perspectiveTransform(corners, homography)
    return ORBMatchResult(
        polygon,
        destination_points,
        template_keypoints,
        query_keypoints,
        matches,
        inlier_mask,
    )
