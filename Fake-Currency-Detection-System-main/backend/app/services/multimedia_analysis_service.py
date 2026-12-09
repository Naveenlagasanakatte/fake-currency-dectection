"""Synchronous PDF, video and camera media processing."""

import time
from uuid import uuid4

import cv2
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT, settings
from app.database.models import AnalysisResult, FeatureResult, MediaArtifact, Scan
from app.services.pdf_service import extract_pdf_pages
from app.services.storage_service import StorageService
from app.services.video_service import extract_video_frames

from currency_intelligence import analyze_currency


def _aggregate_results(results: list[dict]) -> tuple[str, int, int, int]:
    assessments = [item["assessment"] for item in results]
    likely = assessments.count("LIKELY_MATCH")
    mismatch = assessments.count("POTENTIAL_MISMATCH")
    inconclusive = assessments.count("INCONCLUSIVE")
    if inconclusive == len(assessments) or not assessments:
        overall = "INCONCLUSIVE"
    elif likely > mismatch:
        overall = "LIKELY_MATCH"
    elif mismatch > 0:
        overall = "POTENTIAL_MISMATCH"
    else:
        overall = "INCONCLUSIVE"
    return overall, likely, mismatch, inconclusive


def process_pdf(
    db: Session,
    content: bytes,
    original_name: str,
    stored_filename: str,
) -> Scan:
    scan = Scan(
        scan_id=str(uuid4()),
        original_filename=original_name,
        stored_filename=stored_filename,
        media_type="application/pdf",
        file_size=len(content),
        detected_denomination="500",
        processing_status="PROCESSING",
    )
    db.add(scan)
    db.commit()
    started = time.perf_counter()
    storage = StorageService()
    output_dir = storage.upload_dir / f"pdf_{scan.scan_id}"
    page_records = extract_pdf_pages(content, output_dir)
    results = []
    feature_records = []

    for page in page_records:
        cv_result = analyze_currency(
            page["path"],
            template_root=settings.cv_template_root,
            denomination="500",
        )
        results.append(
            {
                "page_number": page["page_number"],
                "assessment": cv_result.overall_assessment,
                "passed_features": cv_result.detected_feature_count,
                "failure_reason": cv_result.failure_reason,
                "quality": cv_result.quality.__dict__,
                "features": [feature.to_dict() for feature in cv_result.features],
            }
        )
        artifact = MediaArtifact(
            artifact_type="pdf_page",
            stored_filename=page["stored_filename"],
            media_type="image/jpeg",
            page_number=page["page_number"],
            artifact_metadata={
                "width": page["width"],
                "height": page["height"],
                "assessment": cv_result.overall_assessment,
            },
        )
        scan.artifacts.append(artifact)
        if len(results) == 1:
            feature_records = [
                FeatureResult(
                    feature_name=feature.feature_name,
                    feature_status=feature.detection_status,
                    average_ssim=feature.average_ssim,
                    maximum_ssim=feature.maximum_ssim,
                    explanation=feature.explanation,
                    error_message=feature.failure_reason,
                )
                for feature in cv_result.features
            ]

    overall, likely, mismatch, inconclusive = _aggregate_results(results)
    analysis = AnalysisResult(
        analysis_summary=(
            "Page-specific experimental visual screening; "
            "the PDF as a whole is not verified."
        ),
        total_features=sum(item["passed_features"] + (
            len(item["features"]) - item["passed_features"]
        ) for item in results),
        passed_features=likely,
        failed_features=mismatch,
        inconclusive_features=inconclusive,
        result_metadata={
            "media_type": "application/pdf",
            "page_count": len(page_records),
            "page_results": results,
        },
        features=feature_records,
    )
    scan.analysis = analysis
    scan.overall_result = overall
    scan.processing_status = "COMPLETED"
    scan.processing_duration = time.perf_counter() - started
    db.commit()
    db.refresh(scan)
    return scan


def process_video(
    db: Session,
    content: bytes,
    original_name: str,
    stored_filename: str,
) -> Scan:
    scan = Scan(
        scan_id=str(uuid4()),
        original_filename=original_name,
        stored_filename=stored_filename,
        media_type="video",
        file_size=len(content),
        detected_denomination="500",
        processing_status="PROCESSING",
    )
    db.add(scan)
    db.commit()
    started = time.perf_counter()
    storage = StorageService()
    video_path = storage.get_path(stored_filename)
    frame_dir = storage.upload_dir / f"video_{scan.scan_id}"
    metadata, frames = extract_video_frames(video_path, frame_dir)
    results = []
    feature_records = []

    for frame in frames:
        cv_result = analyze_currency(
            frame["path"],
            template_root=settings.cv_template_root,
            denomination="500",
        )
        results.append(
            {
                "timestamp_seconds": frame["timestamp_seconds"],
                "assessment": cv_result.overall_assessment,
                "passed_features": cv_result.detected_feature_count,
                "failure_reason": cv_result.failure_reason,
                "quality": cv_result.quality.__dict__,
                "features": [feature.to_dict() for feature in cv_result.features],
            }
        )
        artifact = MediaArtifact(
            artifact_type="video_frame",
            stored_filename=frame["stored_filename"],
            media_type="image/jpeg",
            timestamp_seconds=frame["timestamp_seconds"],
            artifact_metadata={
                "blur_variance": frame["blur_variance"],
                "assessment": cv_result.overall_assessment,
            },
        )
        scan.artifacts.append(artifact)
        if len(results) == 1:
            feature_records = [
                FeatureResult(
                    feature_name=feature.feature_name,
                    feature_status=feature.detection_status,
                    average_ssim=feature.average_ssim,
                    maximum_ssim=feature.maximum_ssim,
                    explanation=feature.explanation,
                    error_message=feature.failure_reason,
                )
                for feature in cv_result.features
            ]

    overall, likely, mismatch, inconclusive = _aggregate_results(results)
    analysis = AnalysisResult(
        analysis_summary=(
            "Sampled-frame experimental visual screening; "
            "the entire video is not authenticated."
        ),
        total_features=len(results),
        passed_features=likely,
        failed_features=mismatch,
        inconclusive_features=inconclusive,
        result_metadata={
            "media_type": "video",
            "video_metadata": metadata,
            "frame_results": results,
        },
        features=feature_records,
    )
    scan.analysis = analysis
    scan.overall_result = overall
    scan.processing_status = "COMPLETED"
    scan.processing_duration = time.perf_counter() - started
    db.commit()
    db.refresh(scan)
    return scan
