"""Health endpoint."""

from fastapi import APIRouter

from app.core.config import settings
from app.database.database import database_is_connected

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health() -> dict:
    cv_available = settings.cv_template_root.is_dir()
    return {
        "status": "ok" if database_is_connected() else "degraded",
        "api_version": settings.app_version,
        "database_connected": database_is_connected(),
        "computer_vision_available": cv_available,
    }
