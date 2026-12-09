"""SQLAlchemy database models."""

from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scan_id: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        index=True,
        nullable=False,
        default=lambda: str(uuid4()),
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    media_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    detected_denomination: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="500",
    )
    overall_result: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    processing_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="UPLOADED",
    )
    processing_duration: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )
    report_location: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    processing_error: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
    )

    analysis: Mapped[Optional["AnalysisResult"]] = relationship(
        back_populates="scan",
        cascade="all, delete-orphan",
        uselist=False,
    )
    artifacts: Mapped[list["MediaArtifact"]] = relationship(
        back_populates="scan",
        cascade="all, delete-orphan",
    )


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scan_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("scans.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    analysis_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    total_features: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    passed_features: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_features: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    inconclusive_features: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    result_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    scan: Mapped["Scan"] = relationship(back_populates="analysis")
    features: Mapped[list["FeatureResult"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
    )


class FeatureResult(Base):
    __tablename__ = "feature_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("analysis_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    feature_name: Mapped[str] = mapped_column(String(100), nullable=False)
    feature_status: Mapped[str] = mapped_column(String(30), nullable=False)
    average_ssim: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    maximum_ssim: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    analysis: Mapped["AnalysisResult"] = relationship(back_populates="features")


class MediaArtifact(Base):
    __tablename__ = "media_artifacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scan_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("scans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    artifact_type: Mapped[str] = mapped_column(String(30), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    media_type: Mapped[str] = mapped_column(String(100), nullable=False)
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timestamp_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    artifact_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    scan: Mapped["Scan"] = relationship(back_populates="artifacts")
