"""Database-derived dashboard statistics endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.repository import dashboard_stats
from app.schemas.scan import DashboardStatsResponse
from app.core.auth import require_api_key

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStatsResponse, dependencies=[Depends(require_api_key)])
async def dashboard(db: Session = Depends(get_db)) -> dict:
    return dashboard_stats(db)
