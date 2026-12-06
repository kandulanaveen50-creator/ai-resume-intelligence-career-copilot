from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class JobMatch(Base):
    __tablename__ = "job_matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    resume_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_job_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    matched_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    missing_required_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    missing_preferred_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    missing_unspecified_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    partially_matched_skills: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    keyword_matches: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    missing_keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    tfidf_score: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    skill_coverage_score: Mapped[float] = mapped_column(Float, nullable=False)
    final_compatibility_score: Mapped[float] = mapped_column(Float, nullable=False)
    scoring_weights: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    score_explanation: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    recommendations: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    model_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    matching_method: Mapped[str] = mapped_column(String(100), nullable=False)
    semantic_status: Mapped[str] = mapped_column(String(30), nullable=False)
    semantic_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    resume: Mapped["Resume"] = relationship("Resume", back_populates="job_matches")
