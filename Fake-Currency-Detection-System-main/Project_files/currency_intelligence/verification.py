"""Final feature-level assessment and conservative overall result."""

from .config import CVConfig, DEFAULT_CONFIG
from .models import FeatureResult


def generate_final_assessment(
    features: list[FeatureResult],
    quality_acceptable: bool,
    config: CVConfig = DEFAULT_CONFIG,
) -> tuple[str, int, str | None]:
    statuses = [feature.detection_status for feature in features]
    evidence_count = sum(status in ("PASS", "POTENTIAL_MISMATCH") for status in statuses)
    inconclusive_count = sum(status == "INCONCLUSIVE" for status in statuses)
    passed_count = sum(status == "PASS" for status in statuses)

    if not quality_acceptable:
        return "INCONCLUSIVE", passed_count, "Image quality is insufficient for a reliable visual comparison"
    if evidence_count < 7 or inconclusive_count >= 4:
        return "INCONCLUSIVE", passed_count, "Insufficient feature evidence for a meaningful assessment"
    if passed_count >= config.likely_match_feature_count:
        return "LIKELY_MATCH", passed_count, None
    return "POTENTIAL_MISMATCH", passed_count, None
