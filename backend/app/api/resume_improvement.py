from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.resume import Resume
from app.models.resume_improvement import ResumeImprovement
from app.schemas.resume_improvement import ResumeImprovementResponse
from app.services.resume_improvement_service import analyze_resume_improvements


router = APIRouter(tags=["resume-improvement"])


def _get_completed_resume(db: Session, resume_id: str) -> Resume:
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    extraction = resume.extraction
    if extraction is None:
        raise HTTPException(
            status_code=409,
            detail="Resume extraction has not been processed yet.",
        )
    if extraction.processing_status != "completed" or not extraction.extracted_text:
        raise HTTPException(
            status_code=409,
            detail="Resume text is unavailable for improvement analysis.",
        )
    return resume


def _response(record: ResumeImprovement) -> ResumeImprovementResponse:
    return ResumeImprovementResponse.model_validate({
        "resume_id": record.resume_id,
        "summary": record.summary,
        "sections": record.sections,
        "disclaimer": record.disclaimer,
        "generated_at": record.generated_at,
    })


@router.post(
    "/resumes/{resume_id}/improvement",
    response_model=ResumeImprovementResponse,
)
def analyze_resume(
    resume_id: str,
    db: Session = Depends(get_db),
) -> ResumeImprovementResponse:
    resume = _get_completed_resume(db, resume_id)
    extraction = resume.extraction
    analysis = analyze_resume_improvements(
        extraction.extracted_text or "",
        extraction.skills,
    )
    record = db.get(ResumeImprovement, resume_id)
    if record is None:
        record = ResumeImprovement(
            resume_id=resume_id,
            summary=analysis["summary"],
            sections=analysis["sections"],
            disclaimer=analysis["disclaimer"],
        )
        db.add(record)
    else:
        record.summary = analysis["summary"]
        record.sections = analysis["sections"]
        record.disclaimer = analysis["disclaimer"]
        record.generated_at = datetime.now(timezone.utc)
    try:
        db.commit()
        db.refresh(record)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save resume improvement analysis.",
        ) from exc
    return _response(record)


@router.get(
    "/resumes/{resume_id}/improvement",
    response_model=ResumeImprovementResponse,
)
def get_resume_improvement(
    resume_id: str,
    db: Session = Depends(get_db),
) -> ResumeImprovementResponse:
    _get_completed_resume(db, resume_id)
    record = db.get(ResumeImprovement, resume_id)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Resume improvement analysis has not been generated.",
        )
    return _response(record)
