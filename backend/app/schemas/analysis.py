"""Feature and analysis API schemas."""

from typing import Optional

from pydantic import BaseModel, ConfigDict


class QualityResponse(BaseModel):
    is_acceptable: bool
    width: int
    height: int
    blur_variance: float
    brightness_mean: float
    failure_reason: Optional[str] = None


class FeatureResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    feature_name: str
    feature_status: str
    average_ssim: Optional[float] = None
    maximum_ssim: Optional[float] = None
    explanation: Optional[str] = None
    error_message: Optional[str] = None


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    analysis_summary: Optional[str] = None
    total_features: int
    passed_features: int
    failed_features: int
    inconclusive_features: int
    result_metadata: dict
    features: list[FeatureResponse] = []
