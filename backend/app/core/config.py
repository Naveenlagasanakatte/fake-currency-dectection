"""Environment-based backend configuration."""

import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

AUTH_ENABLED_VALUE = os.getenv("AUTH_ENABLED", "false").strip().lower()
if AUTH_ENABLED_VALUE not in {"true", "false"}:
    raise ValueError("AUTH_ENABLED must be either 'true' or 'false'.")


BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent


def resolve_path(value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = (BACKEND_ROOT / path).resolve()
    return path


class Settings:
    app_env: str = os.getenv("APP_ENV", "development")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    auth_enabled: bool = AUTH_ENABLED_VALUE == "true"
    api_key: str = os.getenv("API_KEY", "")
    database_url: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BACKEND_ROOT / 'data' / 'currency.db').as_posix()}",
    )
    upload_dir: Path = resolve_path(os.getenv("UPLOAD_DIR", "./data/uploads"))
    max_upload_size: int = int(os.getenv("MAX_UPLOAD_SIZE", str(15 * 1024 * 1024)))
    temp_file_retention_hours: int = int(
        os.getenv("TEMP_FILE_RETENTION_HOURS", "24")
    )
    pdf_max_size: int = int(os.getenv("PDF_MAX_SIZE", str(25 * 1024 * 1024)))
    pdf_max_pages: int = int(os.getenv("PDF_MAX_PAGES", "20"))
    pdf_render_dpi: int = int(os.getenv("PDF_RENDER_DPI", "150"))
    video_max_size: int = int(os.getenv("VIDEO_MAX_SIZE", str(100 * 1024 * 1024)))
    video_max_duration_seconds: int = int(
        os.getenv("VIDEO_MAX_DURATION_SECONDS", "300")
    )
    video_max_width: int = int(os.getenv("VIDEO_MAX_WIDTH", "1920"))
    video_max_height: int = int(os.getenv("VIDEO_MAX_HEIGHT", "1080"))
    video_sample_interval_seconds: float = float(
        os.getenv("VIDEO_SAMPLE_INTERVAL_SECONDS", "2")
    )
    video_max_frames: int = int(os.getenv("VIDEO_MAX_FRAMES", "30"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    allowed_origins: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost,http://127.0.0.1",
        ).split(",")
        if origin.strip()
    ]
    cv_template_root: Path = (
        PROJECT_ROOT / "Project_files" / "Dataset" / "500_Features Dataset"
    ).resolve()


settings = Settings()
