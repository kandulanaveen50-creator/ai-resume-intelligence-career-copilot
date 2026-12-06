from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.database.session import get_db
from app.models.career_recommendation import CareerRecommendation
from app.models.resume import Resume
from app.schemas.career_recommendation import CareerRecommendationResponse
from app.services.career_recommendation_service import recommend_for_resume


router = APIRouter(tags=["career-recommendations"])


def _get_completed_resume(db: Session, resume_id: str) -> Resume:
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    extraction = resume.extraction
    if extraction is None:
        raise HTTPException(status_code=409, detail="Resume extraction has not been processed yet.")
    if extraction.processing_status != "completed" or not extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume text is unavailable for recommendations.")
    return resume


@router.post(
    "/resumes/{resume_id}/recommendations",
    response_model=CareerRecommendationResponse,
)
def generate_career_recommendations(
    resume_id: str,
    limit: int = Query(default=5, ge=1, le=10),
    db: Session = Depends(get_db),
) -> CareerRecommendationResponse:
    resume = _get_completed_resume(db, resume_id)
    recommendations = recommend_for_resume(
        resume.extraction.extracted_text or "",
        resume.extraction.skills,
        limit=limit,
    )
    persisted = db.get(CareerRecommendation, resume_id)
    if persisted is None:
        persisted = CareerRecommendation(
            resume_id=resume_id,
            recommendations=recommendations,
        )
        db.add(persisted)
    else:
        persisted.recommendations = recommendations
        persisted.generated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(persisted)
    return CareerRecommendationResponse.model_validate(persisted)


@router.get(
    "/resumes/{resume_id}/recommendations",
    response_model=CareerRecommendationResponse,
)
def get_career_recommendations(
    resume_id: str,
    db: Session = Depends(get_db),
) -> CareerRecommendationResponse:
    _get_completed_resume(db, resume_id)
    persisted = db.get(CareerRecommendation, resume_id)
    if persisted is None:
        raise HTTPException(
            status_code=404,
            detail="Career recommendations have not been generated for this resume.",
        )
    return CareerRecommendationResponse.model_validate(persisted)
