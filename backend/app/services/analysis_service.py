"""Database integration with the Phase 2 analysis engine."""

import logging
import sys
import time
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np

from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT, settings
from app.core.exceptions import MissingStoredFileError, ScanConflictError
from app.database.models import AnalysisResult, FeatureResult, MediaArtifact, Scan
from app.services.storage_service import StorageService

LOGGER = logging.getLogger(__name__)

PROJECT_FILES = PROJECT_ROOT / "Project_files"
if str(PROJECT_FILES) not in sys.path:
    sys.path.insert(0, str(PROJECT_FILES))

from currency_intelligence import analyze_currency
from currency_intelligence.exceptions import InvalidImageError
from currency_intelligence.visualization import draw_analysis


def run_analysis(db: Session, scan: Scan) -> Scan:
    if scan.processing_status == "COMPLETED" and scan.analysis is not None:
        return scan
    if scan.processing_status == "PROCESSING":
        raise ScanConflictError(
            "This scan is already being processed.",
            409,
        )

    storage = StorageService()
    file_path = storage.get_path(scan.stored_filename)
    if not storage.exists(scan.stored_filename):
        scan.processing_status = "FAILED"
        scan.overall_result = "INCONCLUSIVE"
        db.commit()
        raise MissingStoredFileError()

    scan.processing_status = "PROCESSING"
    db.commit()
    started = time.perf_counter()

    try:
        cv_result = analyze_currency(
            file_path,
            template_root=settings.cv_template_root,
            denomination=scan.detected_denomination,
        )
    except InvalidImageError as exc:
        scan.processing_status = "FAILED"
        scan.overall_result = "INCONCLUSIVE"
        scan.processing_duration = time.perf_counter() - started
        db.commit()
        LOGGER.warning(
            "Computer vision failed for scan %s: %s",
            scan.scan_id,
            str(exc),
        )
        raise
    except Exception as exc:
        scan.processing_status = "FAILED"
        scan.overall_result = "INCONCLUSIVE"
        scan.processing_duration = time.perf_counter() - started
        db.commit()
        LOGGER.exception("Unexpected analysis failure for scan %s", scan.scan_id)
        raise InvalidImageError("Computer vision analysis failed.") from exc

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

    passed = sum(record.feature_status == "PASS" for record in feature_records)
    failed = sum(
        record.feature_status == "POTENTIAL_MISMATCH"
        for record in feature_records
    )
    inconclusive = sum(
        record.feature_status == "INCONCLUSIVE"
        for record in feature_records
    )

    if scan.analysis is not None:
        db.delete(scan.analysis)
        db.flush()

    analysis = AnalysisResult(
        analysis_summary=cv_result.disclaimer,
        total_features=len(feature_records),
        passed_features=passed,
        failed_features=failed,
        inconclusive_features=inconclusive,
        result_metadata={
            "denomination": cv_result.denomination,
            "failure_reason": cv_result.failure_reason,
            "quality": cv_result.quality.__dict__,
            "disclaimer": cv_result.disclaimer,
        },
        features=feature_records,
    )
    scan.analysis = analysis
    scan.overall_result = cv_result.overall_assessment
    scan.detected_denomination = cv_result.denomination
    scan.processing_status = "COMPLETED"
    scan.processing_duration = time.perf_counter() - started
    try:
        image = cv2.imread(str(file_path), cv2.IMREAD_COLOR)
        if image is not None:
            height, width = image.shape[:2]
            boundary = np.array(
                [
                    [0, 0],
                    [width - 1, 0],
                    [width - 1, height - 1],
                    [0, height - 1],
                ],
                dtype=np.float32,
            )
            annotation_dir = storage.upload_dir / "annotations"
            annotation_dir.mkdir(parents=True, exist_ok=True)
            output = annotation_dir / f"{scan.scan_id}_{uuid4().hex}.jpg"
            draw_analysis(image, image, boundary, cv_result, output)
            relative = output.relative_to(storage.upload_dir).as_posix()
            scan.artifacts.append(
                MediaArtifact(
                    artifact_type="annotation",
                    stored_filename=relative,
                    media_type="image/jpeg",
                    artifact_metadata={
                        "width": width,
                        "height": height,
                        "assessment": cv_result.overall_assessment,
                    },
                )
            )
    except Exception:
        LOGGER.exception("Could not create annotation artifact for scan %s", scan.scan_id)
    db.commit()
    db.refresh(scan)
    return scan
