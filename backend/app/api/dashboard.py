from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.job_match import JobMatch
from app.models.resume import Resume
from app.models.resume_extraction import ResumeExtraction
from app.schemas.dashboard import DashboardJobMatchResponse, DashboardSummaryResponse
from app.schemas.job_match import JobMatchResponse
from app.schemas.resume import ResumeResponse, SkillMatchResponse

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(db: Session = Depends(get_db)) -> DashboardSummaryResponse:
    total_resumes = db.query(func.count(Resume.id)).scalar() or 0
    processing_counts = {
        str(processing_status): int(count)
        for processing_status, count in (
            db.query(ResumeExtraction.processing_status, func.count(Resume.id))
            .join(Resume, Resume.id == ResumeExtraction.resume_id)
            .group_by(ResumeExtraction.processing_status)
            .all()
        )
    }
    resumes_without_extraction = (
        db.query(func.count(Resume.id))
        .outerjoin(ResumeExtraction, Resume.id == ResumeExtraction.resume_id)
        .filter(ResumeExtraction.resume_id.is_(None))
        .scalar()
        or 0
    )
    if resumes_without_extraction:
        processing_counts["pending"] = processing_counts.get("pending", 0) + int(
            resumes_without_extraction
        )

    latest_resume = (
        db.query(Resume)
        .order_by(Resume.created_at.desc())
        .first()
    )
    latest_skills = (
        latest_resume.extraction.skills
        if latest_resume and latest_resume.extraction
        else []
    )
    recent_matches = (
        db.query(JobMatch, Resume.original_filename)
        .join(Resume, Resume.id == JobMatch.resume_id)
        .order_by(JobMatch.created_at.desc())
        .limit(5)
        .all()
    )

    return DashboardSummaryResponse(
        total_resumes=int(total_resumes),
        processing_counts=processing_counts,
        latest_resume=(
            ResumeResponse.model_validate(latest_resume)
            if latest_resume
            else None
        ),
        latest_resume_skills=[
            SkillMatchResponse.model_validate(skill)
            for skill in latest_skills
        ],
        recent_job_matches=[
            DashboardJobMatchResponse(
                **JobMatchResponse.model_validate(match).model_dump(),
                resume_filename=filename,
            )
            for match, filename in recent_matches
        ],
    )
