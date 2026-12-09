"""Browser webcam capture and analysis endpoint."""

from uuid import uuid4

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Scan
from app.schemas.scan import ScanResponse
from app.services.analysis_service import run_analysis
from app.services.media_service import validate_image_upload
from app.services.storage_service import StorageService
from app.core.auth import require_api_key

router = APIRouter(prefix="/camera", tags=["camera"])


@router.post("/analyze", response_model=ScanResponse, dependencies=[Depends(require_api_key)])
async def analyze_camera_capture(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> object:
    content = await file.read()
    validate_image_upload(
        content,
        file.filename or "camera_capture.jpg",
        file.content_type,
    )
    storage = StorageService()
    stored_filename, media_type = storage.save(
        content,
        file.filename or "camera_capture.jpg",
    )
    scan = Scan(
        scan_id=str(uuid4()),
        original_filename=file.filename or "camera_capture.jpg",
        stored_filename=stored_filename,
        media_type=media_type,
        file_size=len(content),
        detected_denomination="500",
        processing_status="UPLOADED",
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return run_analysis(db, scan)
