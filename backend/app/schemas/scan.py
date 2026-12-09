"""Scan and dashboard API schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import AnalysisResponse


class ScanCreateResponse(BaseModel):
    scan_id: str
    original_filename: str
    media_type: str
    file_size: int
    processing_status: str
    created_at: datetime


class ScanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    scan_id: str
    original_filename: str
    media_type: str
    file_size: int
    detected_denomination: str
    overall_result: Optional[str] = None
    processing_status: str
    processing_duration: Optional[float] = None
    report_location: Optional[str] = None
    processing_error: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    analysis: Optional[AnalysisResponse] = None


class HistoryResponse(BaseModel):
    items: list[ScanResponse]
    page: int
    page_size: int
    total: int
    total_pages: int


class DashboardStatsResponse(BaseModel):
    total_scans: int
    likely_match_count: int
    potential_mismatch_count: int
    inconclusive_count: int
    failed_processing_count: int
    recent_scan_count: int
