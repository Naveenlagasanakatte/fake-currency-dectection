"""Image upload endpoint."""

from uuid import uuid4

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Scan
from app.schemas.scan import ScanCreateResponse
from app.services.media_service import validate_image_upload
from app.services.storage_service import StorageService
from app.services.pdf_service import validate_pdf
from app.services.video_service import validate_video
from app.services.multimedia_analysis_service import process_pdf, process_video
from app.services.analysis_service import run_analysis
from app.core.auth import require_api_key
from app.core.auth import require_api_key

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/image", response_model=ScanCreateResponse, dependencies=[Depends(require_api_key)])
async def upload_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> Scan:
    content = await file.read()
    validate_image_upload(
        content,
        file.filename or "",
        file.content_type,
    )
    storage = StorageService()
    stored_filename, media_type = storage.save(
        content,
        file.filename or "upload.jpg",
    )
    scan = Scan(
        scan_id=str(uuid4()),
        original_filename=file.filename or "upload.jpg",
        stored_filename=stored_filename,
        media_type=media_type,
        file_size=len(content),
        detected_denomination="500",
        processing_status="UPLOADED",
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


@router.post("/pdf", dependencies=[Depends(require_api_key)])
async def upload_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    content = await file.read()
    validate_pdf(content, file.filename or "")
    storage = StorageService()
    stored_filename, _ = storage.save(content, file.filename or "document.pdf")
    scan = process_pdf(
        db,
        content,
        file.filename or "document.pdf",
        stored_filename,
    )
    return {
        "scan_id": scan.scan_id,
        "processing_status": scan.processing_status,
        "overall_result": scan.overall_result,
        "page_count": (
            scan.analysis.result_metadata.get("page_count", 0)
            if scan.analysis
            else 0
        ),
    }


@router.post("/video", dependencies=[Depends(require_api_key)])
async def upload_video(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    content = await file.read()
    validate_video(content, file.filename or "")
    storage = StorageService()
    stored_filename, _ = storage.save(content, file.filename or "video.mp4")
    scan = process_video(
        db,
        content,
        file.filename or "video.mp4",
        stored_filename,
    )
    return {
        "scan_id": scan.scan_id,
        "processing_status": scan.processing_status,
        "overall_result": scan.overall_result,
        "video_metadata": (
            scan.analysis.result_metadata.get("video_metadata", {})
            if scan.analysis
            else {}
        ),
    }
