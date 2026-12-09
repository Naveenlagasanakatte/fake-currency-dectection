"""Preview and downloadable report endpoints."""

from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, ScanNotFoundError
from app.database.database import get_db
from app.database.repository import get_scan
from app.services.report_service import generate_report
from app.services.storage_service import StorageService
from app.core.auth import require_api_key

router = APIRouter(prefix="/scans", tags=["media"])


@router.get("/{scan_id}/preview", dependencies=[Depends(require_api_key)])
async def preview_scan(
    scan_id: str,
    db: Session = Depends(get_db),
):
    scan = get_scan(db, scan_id)
    if scan is None:
        raise ScanNotFoundError(scan_id)
    path = StorageService().get_path(scan.stored_filename)
    if not path.is_file():
        raise AppError("The original media file is missing.", 410)
    return FileResponse(path, filename=scan.original_filename)


@router.get("/{scan_id}/annotations", dependencies=[Depends(require_api_key)])
async def preview_annotations(
    scan_id: str,
    db: Session = Depends(get_db),
):
    scan = get_scan(db, scan_id)
    if scan is None:
        raise ScanNotFoundError(scan_id)
    artifact = next(
        (
            item
            for item in scan.artifacts
            if item.artifact_type in {"annotation", "feature"}
        ),
        None,
    )
    if artifact is None:
        raise AppError("No annotation is available for this scan.", 404)
    path = StorageService().get_path(artifact.stored_filename)
    if not path.is_file():
        raise AppError("The annotation file is missing.", 410)
    return FileResponse(path, media_type=artifact.media_type)


@router.get("/{scan_id}/frames", dependencies=[Depends(require_api_key)])
async def scan_frames(
    scan_id: str,
    db: Session = Depends(get_db),
) -> dict:
    scan = get_scan(db, scan_id)
    if scan is None:
        raise ScanNotFoundError(scan_id)
    items = [
        {
            "artifact_type": artifact.artifact_type,
            "stored_filename": artifact.stored_filename,
            "media_type": artifact.media_type,
            "page_number": artifact.page_number,
            "timestamp_seconds": artifact.timestamp_seconds,
            "metadata": artifact.artifact_metadata,
        }
        for artifact in scan.artifacts
        if artifact.artifact_type in {"pdf_page", "video_frame"}
    ]
    return {"scan_id": scan_id, "items": items}


@router.get("/{scan_id}/report", dependencies=[Depends(require_api_key)])
async def download_report(
    scan_id: str,
    db: Session = Depends(get_db),
):
    scan = get_scan(db, scan_id)
    if scan is None:
        raise ScanNotFoundError(scan_id)
    if scan.report_location:
        path = StorageService().get_path(scan.report_location)
        if path.is_file():
            return FileResponse(
                path,
                media_type="application/pdf",
                filename=f"currency-analysis-{scan_id}.pdf",
            )
    path = generate_report(scan)
    relative = path.relative_to(StorageService().upload_dir).as_posix()
    scan.report_location = relative
    db.commit()
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"currency-analysis-{scan_id}.pdf",
    )
