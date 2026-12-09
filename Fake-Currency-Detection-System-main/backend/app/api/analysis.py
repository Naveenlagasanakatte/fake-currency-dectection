"""Scan analysis endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, ScanNotFoundError
from app.database.database import get_db
from app.database.repository import get_scan
from app.schemas.scan import ScanResponse
from app.services.analysis_service import run_analysis
from currency_intelligence.exceptions import InvalidImageError
from app.core.auth import require_api_key

router = APIRouter(prefix="", tags=["analysis"])


@router.post("/analyze/{scan_id}", response_model=ScanResponse, dependencies=[Depends(require_api_key)])
async def analyze_scan(
    scan_id: str,
    db: Session = Depends(get_db),
) -> object:
    scan = get_scan(db, scan_id)
    if scan is None:
        raise ScanNotFoundError(scan_id)
    try:
        return run_analysis(db, scan)
    except InvalidImageError as exc:
        raise AppError(str(exc), 422) from exc
