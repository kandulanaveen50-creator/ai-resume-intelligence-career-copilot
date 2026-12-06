from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="uploaded")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    extraction: Mapped["ResumeExtraction | None"] = relationship(
        "ResumeExtraction",
        back_populates="resume",
        cascade="all, delete-orphan",
        uselist=False,
    )
    job_matches: Mapped[list["JobMatch"]] = relationship(
        "JobMatch",
        back_populates="resume",
        cascade="all, delete-orphan",
    )
    career_recommendations: Mapped["CareerRecommendation | None"] = relationship(
        "CareerRecommendation",
        back_populates="resume",
        cascade="all, delete-orphan",
        uselist=False,
    )
    improvement: Mapped["ResumeImprovement | None"] = relationship(
        "ResumeImprovement",
        back_populates="resume",
        cascade="all, delete-orphan",
        uselist=False,
    )
    interview_preparation: Mapped["InterviewPreparation | None"] = relationship(
        "InterviewPreparation",
        back_populates="resume",
        cascade="all, delete-orphan",
        uselist=False,
    )

    @property
    def processing_status(self) -> str:
        return self.extraction.processing_status if self.extraction else "pending"

    @property
    def processing_error(self) -> str | None:
        return self.extraction.error_message if self.extraction else None
