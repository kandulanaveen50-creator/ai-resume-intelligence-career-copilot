from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.interview_preparation import InterviewPreparation
from app.models.job_match import JobMatch
from app.models.resume import Resume
from app.schemas.interview_preparation import (
    InterviewPreparationCreate,
    InterviewPreparationResponse,
)
from app.services.interview_preparation_service import generate_interview_preparation


router = APIRouter(tags=["interview-preparation"])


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
            detail="Resume text is unavailable for interview preparation.",
        )
    return resume


def _job_description(
    db: Session,
    resume_id: str,
    payload: InterviewPreparationCreate,
) -> tuple[JobMatch | None, str | None]:
    if payload.job_match_id:
        match = db.get(JobMatch, payload.job_match_id)
        if match is None or match.resume_id != resume_id:
            raise HTTPException(
                status_code=404,
                detail="Saved job match not found for this resume.",
            )
        return match, match.job_description
    return None, payload.job_description


def _response(record: InterviewPreparation) -> InterviewPreparationResponse:
    return InterviewPreparationResponse.model_validate(record)


@router.post(
    "/resumes/{resume_id}/interview-preparation",
    response_model=InterviewPreparationResponse,
)
def create_interview_preparation(
    resume_id: str,
    payload: InterviewPreparationCreate,
    db: Session = Depends(get_db),
) -> InterviewPreparationResponse:
    resume = _get_completed_resume(db, resume_id)
    match, job_description = _job_description(db, resume_id, payload)
    extraction = resume.extraction
    questions = generate_interview_preparation(
        extraction.extracted_text or "",
        extraction.skills,
        category=payload.category,
        difficulty=payload.difficulty,
        question_count=payload.question_count,
        job_description=job_description,
        job_title=match.job_title if match else None,
    )
    record = db.get(InterviewPreparation, resume_id)
    if record is None:
        record = InterviewPreparation(
            resume_id=resume_id,
            job_match_id=match.id if match else None,
            category=payload.category,
            difficulty=payload.difficulty,
            question_count=payload.question_count,
            questions=questions,
            disclaimer=(
                "Questions and sample answers use deterministic templates and "
                "resume/job-description text. Verify every statement; bracketed "
                "text requires your own accurate details."
            ),
        )
        db.add(record)
    else:
        record.job_match_id = match.id if match else None
        record.category = payload.category
        record.difficulty = payload.difficulty
        record.question_count = payload.question_count
        record.questions = questions
        record.generated_at = datetime.now(timezone.utc)
    try:
        db.commit()
        db.refresh(record)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save interview preparation.",
        ) from exc
    return _response(record)


@router.get(
    "/resumes/{resume_id}/interview-preparation",
    response_model=InterviewPreparationResponse,
)
def get_interview_preparation(
    resume_id: str,
    db: Session = Depends(get_db),
) -> InterviewPreparationResponse:
    _get_completed_resume(db, resume_id)
    record = db.get(InterviewPreparation, resume_id)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Interview preparation has not been generated for this resume.",
        )
    return _response(record)
