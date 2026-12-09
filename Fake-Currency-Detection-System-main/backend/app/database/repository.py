"""Database repository operations."""

from datetime import datetime
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.database.models import AnalysisResult, Scan


def get_scan(db: Session, scan_id: str) -> Optional[Scan]:
    statement = (
        select(Scan)
        .options(
            selectinload(Scan.analysis).selectinload(AnalysisResult.features),
            selectinload(Scan.artifacts),
        )
        .where(Scan.scan_id == scan_id)
    )
    return db.scalar(statement)


def list_scans(
    db: Session,
    page: int,
    page_size: int,
    search: Optional[str],
    result: Optional[str],
    date_from: Optional[datetime],
    date_to: Optional[datetime],
) -> tuple[list[Scan], int]:
    statement = select(Scan).options(selectinload(Scan.analysis))
    count_statement = select(func.count(Scan.id))

    if search:
        like = f"%{search}%"
        condition = or_(
            Scan.original_filename.ilike(like),
            Scan.scan_id.ilike(like),
        )
        statement = statement.where(condition)
        count_statement = count_statement.where(condition)
    if result:
        statement = statement.where(Scan.overall_result == result)
        count_statement = count_statement.where(Scan.overall_result == result)
    if date_from:
        statement = statement.where(Scan.created_at >= date_from)
        count_statement = count_statement.where(Scan.created_at >= date_from)
    if date_to:
        statement = statement.where(Scan.created_at <= date_to)
        count_statement = count_statement.where(Scan.created_at <= date_to)

    statement = (
        statement.order_by(Scan.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    total = db.scalar(count_statement) or 0
    return list(db.scalars(statement).all()), total


def dashboard_stats(db: Session) -> dict:
    total = db.scalar(select(func.count(Scan.id))) or 0
    likely = db.scalar(
        select(func.count(Scan.id)).where(Scan.overall_result == "LIKELY_MATCH")
    ) or 0
    mismatch = db.scalar(
        select(func.count(Scan.id)).where(
            Scan.overall_result == "POTENTIAL_MISMATCH"
        )
    ) or 0
    inconclusive = db.scalar(
        select(func.count(Scan.id)).where(Scan.overall_result == "INCONCLUSIVE")
    ) or 0
    failed = db.scalar(
        select(func.count(Scan.id)).where(Scan.processing_status == "FAILED")
    ) or 0
    recent = db.scalar(
        select(func.count(Scan.id)).where(
            Scan.created_at >= func.datetime("now", "-24 hours")
        )
    ) or 0
    return {
        "total_scans": total,
        "likely_match_count": likely,
        "potential_mismatch_count": mismatch,
        "inconclusive_count": inconclusive,
        "failed_processing_count": failed,
        "recent_scan_count": recent,
    }
