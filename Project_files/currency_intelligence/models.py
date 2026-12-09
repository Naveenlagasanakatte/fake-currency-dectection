"""Structured result types for currency analysis."""

from dataclasses import asdict, dataclass
from typing import Optional

import numpy as np


@dataclass
class QualityResult:
    is_acceptable: bool
    width: int
    height: int
    blur_variance: float
    brightness_mean: float
    failure_reason: Optional[str] = None


@dataclass
class FeatureResult:
    feature_name: str
    feature_id: str
    detection_status: str
    average_ssim: Optional[float] = None
    maximum_ssim: Optional[float] = None
    extracted_image: Optional[np.ndarray] = None
    explanation: str = ""
    failure_reason: Optional[str] = None
    measured_value: Optional[float] = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data.pop("extracted_image", None)
        return data


@dataclass
class CurrencyAnalysisResult:
    denomination: str
    overall_assessment: str
    detected_feature_count: int
    processing_status: str
    quality: QualityResult
    features: list[FeatureResult]
    failure_reason: Optional[str] = None
    disclaimer: str = (
        "Experimental visual screening tool; not an official banknote "
        "authentication or scientific authenticity probability."
    )

    def to_dict(self) -> dict:
        return {
            "denomination": self.denomination,
            "overall_assessment": self.overall_assessment,
            "detected_feature_count": self.detected_feature_count,
            "processing_status": self.processing_status,
            "quality": asdict(self.quality),
            "features": [feature.to_dict() for feature in self.features],
            "failure_reason": self.failure_reason,
            "disclaimer": self.disclaimer,
        }
