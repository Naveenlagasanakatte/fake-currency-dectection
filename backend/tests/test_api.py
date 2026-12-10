import os
import tempfile
from pathlib import Path

import pytest
import cv2
import pymupdf
from fastapi.testclient import TestClient

TEMP_DB = tempfile.mkdtemp()
DATABASE_PATH = Path(TEMP_DB) / "test.db"
UPLOAD_PATH = Path(TEMP_DB) / "uploads"
os.environ["DATABASE_URL"] = f"sqlite:///{DATABASE_PATH.as_posix()}"
os.environ["UPLOAD_DIR"] = UPLOAD_PATH.as_posix()
os.environ["ALLOWED_ORIGINS"] = "http://localhost"
os.environ["AUTH_ENABLED"] = "true"
os.environ["API_KEY"] = "test-api-key"

from app.core.config import settings
from app.database.database import Base, SessionLocal, engine, get_db
from app.database.models import AnalysisResult, FeatureResult, Scan
from app.main import app


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_IMAGE = (
    PROJECT_ROOT
    / "Project_files"
    / "Dataset"
    / "500_dataset"
    / "500_s1.jpg"
)


@pytest.fixture()
def client():
    settings.upload_dir = UPLOAD_PATH
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    UPLOAD_PATH.mkdir(parents=True, exist_ok=True)
    with TestClient(app) as test_client:
        test_client.headers.update({"X-API-Key": "test-api-key"})
        yield test_client
    Base.metadata.drop_all(bind=engine)


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["database_connected"] is True
    assert response.json()["computer_vision_available"] is True


def test_protected_endpoint_requires_api_key(monkeypatch):
    monkeypatch.setattr(settings, "auth_enabled", True)
    with TestClient(app) as unauthenticated:
        response = unauthenticated.get("/api/v1/scans")
    assert response.status_code == 401


def test_upload_and_analysis_work_without_api_key_when_auth_is_disabled(
    client,
    monkeypatch,
):
    monkeypatch.setattr(settings, "auth_enabled", False)
    client.headers.clear()
    upload = client.post(
        "/api/v1/upload/image",
        files={"file": ("500_s1.jpg", DATASET_IMAGE.read_bytes(), "image/jpeg")},
    )
    assert upload.status_code == 200

    scan_id = upload.json()["scan_id"]
    response = client.post(f"/api/v1/analyze/{scan_id}")
    assert response.status_code == 200
    assert response.json()["processing_status"] == "COMPLETED"


def test_image_upload_success(client):
    content = DATASET_IMAGE.read_bytes()
    response = client.post(
        "/api/v1/upload/image",
        files={"file": ("500_s1.jpg", content, "image/jpeg")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["processing_status"] == "UPLOADED"
    assert payload["scan_id"]
    assert payload["original_filename"] == "500_s1.jpg"


def test_unsupported_extension(client):
    response = client.post(
        "/api/v1/upload/image",
        files={"file": ("note.txt", b"not an image", "text/plain")},
    )
    assert response.status_code == 415


def test_invalid_image_content(client):
    response = client.post(
        "/api/v1/upload/image",
        files={"file": ("broken.jpg", b"broken image", "image/jpeg")},
    )
    assert response.status_code == 400


def test_oversized_file(client):
    response = client.post(
        "/api/v1/upload/image",
        files={"file": ("large.jpg", b"0" * (settings.max_upload_size + 1), "image/jpeg")},
    )
    assert response.status_code == 413


def test_real_dataset_analysis_integration(client):
    upload = client.post(
        "/api/v1/upload/image",
        files={"file": ("500_s1.jpg", DATASET_IMAGE.read_bytes(), "image/jpeg")},
    )
    scan_id = upload.json()["scan_id"]
    response = client.post(f"/api/v1/analyze/{scan_id}")
    assert response.status_code == 200
    payload = response.json()
    assert payload["processing_status"] == "COMPLETED"
    assert payload["overall_result"] in {
        "LIKELY_MATCH",
        "POTENTIAL_MISMATCH",
        "INCONCLUSIVE",
    }
    assert payload["analysis"]["total_features"] == 10
    assert len(payload["analysis"]["features"]) == 10


def test_missing_scan(client):
    response = client.post("/api/v1/analyze/not-a-real-scan")
    assert response.status_code == 404


def test_mocked_analysis_inconclusive(client, monkeypatch):
    upload = client.post(
        "/api/v1/upload/image",
        files={"file": ("500_s1.jpg", DATASET_IMAGE.read_bytes(), "image/jpeg")},
    )
    scan_id = upload.json()["scan_id"]

    def mock_run(db, scan):
        analysis = AnalysisResult(
            analysis_summary="Experimental visual screening",
            total_features=1,
            passed_features=0,
            failed_features=0,
            inconclusive_features=1,
            result_metadata={"quality": {"is_acceptable": False}},
            features=[
                FeatureResult(
                    feature_name="Feature 1",
                    feature_status="INCONCLUSIVE",
                    explanation="Insufficient evidence.",
                    error_message="Poor image quality",
                )
            ],
        )
        scan.analysis = analysis
        scan.overall_result = "INCONCLUSIVE"
        scan.processing_status = "COMPLETED"
        scan.processing_duration = 0.01
        db.commit()
        db.refresh(scan)
        return scan

    monkeypatch.setattr("app.api.analysis.run_analysis", mock_run)
    response = client.post(f"/api/v1/analyze/{scan_id}")
    assert response.status_code == 200
    assert response.json()["overall_result"] == "INCONCLUSIVE"


def test_history_pagination(client):
    for index in range(3):
        client.post(
            "/api/v1/upload/image",
            files={"file": (f"{index}.jpg", DATASET_IMAGE.read_bytes(), "image/jpeg")},
        )
    response = client.get("/api/v1/scans?page=1&page_size=2")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 3
    assert len(payload["items"]) == 2
    assert payload["total_pages"] == 2


def test_scan_details(client):
    upload = client.post(
        "/api/v1/upload/image",
        files={"file": ("500_s1.jpg", DATASET_IMAGE.read_bytes(), "image/jpeg")},
    )
    scan_id = upload.json()["scan_id"]
    response = client.get(f"/api/v1/scans/{scan_id}")
    assert response.status_code == 200
    assert response.json()["scan_id"] == scan_id


def test_scan_delete(client):
    upload = client.post(
        "/api/v1/upload/image",
        files={"file": ("500_s1.jpg", DATASET_IMAGE.read_bytes(), "image/jpeg")},
    )
    scan_id = upload.json()["scan_id"]
    response = client.delete(f"/api/v1/scans/{scan_id}")
    assert response.status_code == 200
    assert response.json()["deleted"] is True
    assert client.get(f"/api/v1/scans/{scan_id}").status_code == 404


def test_dashboard_stats(client):
    response = client.get("/api/v1/dashboard/stats")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_scans"] == 0
    assert payload["likely_match_count"] == 0
    assert payload["failed_processing_count"] == 0


def test_database_relationships():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        scan = Scan(
            original_filename="relationship.jpg",
            stored_filename="relationship.jpg",
            media_type="image/jpeg",
            file_size=100,
            detected_denomination="500",
            processing_status="COMPLETED",
            overall_result="INCONCLUSIVE",
        )
        analysis = AnalysisResult(
            analysis_summary="test",
            total_features=1,
            passed_features=0,
            failed_features=0,
            inconclusive_features=1,
            result_metadata={},
            features=[
                FeatureResult(
                    feature_name="Feature 1",
                    feature_status="INCONCLUSIVE",
                )
            ],
        )
        scan.analysis = analysis
        db.add(scan)
        db.commit()
        db.refresh(scan)
        assert scan.analysis.features[0].feature_name == "Feature 1"
        db.delete(scan)
        db.commit()
    finally:
        db.close()


def test_camera_capture_analysis(client):
    content = DATASET_IMAGE.read_bytes()
    response = client.post(
        "/api/v1/camera/analyze",
        files={"file": ("camera_capture.jpg", content, "image/jpeg")},
    )
    assert response.status_code == 200
    assert response.json()["processing_status"] == "COMPLETED"
    assert response.json()["analysis"]["total_features"] == 10


def test_pdf_upload_and_page_analysis(client):
    pdf_path = Path(TEMP_DB) / "fixture.pdf"
    document = pymupdf.open()
    page = document.new_page(width=612, height=792)
    page.insert_text((72, 72), "Indian Currency Intelligence PDF test")
    document.save(str(pdf_path))
    document.close()
    response = client.post(
        "/api/v1/upload/pdf",
        files={"file": ("fixture.pdf", pdf_path.read_bytes(), "application/pdf")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["page_count"] == 1
    assert payload["processing_status"] == "COMPLETED"


def test_report_generation(client):
    upload = client.post(
        "/api/v1/upload/image",
        files={"file": ("500_s1.jpg", DATASET_IMAGE.read_bytes(), "image/jpeg")},
    )
    scan_id = upload.json()["scan_id"]
    analysis = client.post(f"/api/v1/analyze/{scan_id}")
    assert analysis.status_code == 200
    report = client.get(f"/api/v1/scans/{scan_id}/report")
    assert report.status_code == 200
    assert report.headers["content-type"].startswith("application/pdf")
    assert report.content.startswith(b"%PDF")


def test_preview_endpoint(client):
    upload = client.post(
        "/api/v1/upload/image",
        files={"file": ("500_s1.jpg", DATASET_IMAGE.read_bytes(), "image/jpeg")},
    )
    scan_id = upload.json()["scan_id"]
    preview = client.get(f"/api/v1/scans/{scan_id}/preview")
    assert preview.status_code == 200
    assert preview.headers["content-type"].startswith("image/jpeg")


def test_video_upload(client):
    video_path = Path(TEMP_DB) / "fixture.avi"
    writer = cv2.VideoWriter(
        str(video_path),
        cv2.VideoWriter_fourcc(*"MJPG"),
        10.0,
        (320, 240),
    )
    if writer.isOpened():
        for index in range(12):
            frame = cv2.randu(
                __import__("numpy").zeros((240, 320, 3), dtype="uint8"),
                (index * 20) % 255,
                255,
            )
            writer.write(frame)
        writer.release()
        response = client.post(
            "/api/v1/upload/video",
            files={"file": ("fixture.avi", video_path.read_bytes(), "video/x-msvideo")},
        )
        assert response.status_code == 200
        assert response.json()["processing_status"] == "COMPLETED"
