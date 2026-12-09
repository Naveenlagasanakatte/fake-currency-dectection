"""Scan history, details and deletion endpoints."""

from datetime import datetime
from math import ceil
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.exceptions import ScanNotFoundError
from app.database.database import get_db
from app.database.repository import get_scan, list_scans
from app.schemas.scan import HistoryResponse, ScanResponse
from app.services.storage_service import StorageService
from app.core.auth import require_api_key

router = APIRouter(prefix="/scans", tags=["history"])


@router.get("", response_model=HistoryResponse, dependencies=[Depends(require_api_key)])
async def history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    result: Optional[str] = Query(
        None,
        pattern="^(LIKELY_MATCH|POTENTIAL_MISMATCH|INCONCLUSIVE)$",
    ),
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    db: Session = Depends(get_db),
) -> HistoryResponse:
    scans, total = list_scans(
        db,
        page,
        page_size,
        search,
        result,
        date_from,
        date_to,
    )
    return HistoryResponse(
        items=scans,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=ceil(total / page_size) if total else 0,
    )


@router.get("/{scan_id}", response_model=ScanResponse, dependencies=[Depends(require_api_key)])
async def scan_details(
    scan_id: str,
    db: Session = Depends(get_db),
) -> object:
    scan = get_scan(db, scan_id)
    if scan is None:
        raise ScanNotFoundError(scan_id)
    return scan


@router.delete("/{scan_id}", dependencies=[Depends(require_api_key)])
async def delete_scan(
    scan_id: str,
    db: Session = Depends(get_db),
) -> dict:
    scan = get_scan(db, scan_id)
    if scan is None:
        raise ScanNotFoundError(scan_id)
    storage = StorageService()
    storage.delete(scan.stored_filename)
    if scan.report_location:
        storage.delete(scan.report_location)
    for artifact in scan.artifacts:
        storage.delete(artifact.stored_filename)
    db.delete(scan)
    db.commit()
    return {"deleted": True, "scan_id": scan_id}
