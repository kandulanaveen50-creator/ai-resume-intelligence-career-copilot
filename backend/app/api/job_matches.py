from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.ml.semantic_matcher import calculate_semantic_match
from app.ml.tfidf_matcher import calculate_tfidf_match
from app.models.job_match import JobMatch
from app.models.resume import Resume
from app.schemas.job_match import JobMatchCreate, JobMatchResponse
from app.services.job_matching_service import (
    build_recommendations,
    calculate_compatibility,
    calculate_skill_match,
    extract_job_skills,
)

router = APIRouter(tags=["job-matches"])


def _get_resume(db: Session, resume_id: str) -> Resume:
    resume = db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if resume.extraction is None:
        raise HTTPException(status_code=409, detail="Resume extraction has not been processed yet.")
    if resume.extraction.processing_status != "completed" or not resume.extraction.extracted_text:
        raise HTTPException(status_code=409, detail="Resume text is unavailable for matching.")
    return resume


@router.post("/resumes/{resume_id}/matches", response_model=JobMatchResponse, status_code=status.HTTP_201_CREATED)
def create_job_match(
    resume_id: str,
    payload: JobMatchCreate,
    db: Session = Depends(get_db),
) -> JobMatchResponse:
    resume = _get_resume(db, resume_id)
    resume_text = resume.extraction.extracted_text or ""

    job_skills = extract_job_skills(payload.job_description)
    skill_match = calculate_skill_match(resume.extraction.skills, job_skills)
    tfidf = calculate_tfidf_match(resume_text, payload.job_description)
    settings = get_settings()
    semantic = calculate_semantic_match(
        resume_text,
        payload.job_description,
        model_name=settings.semantic_model_name,
        enabled=settings.semantic_model_enabled,
    )
    compatibility = calculate_compatibility(
        float(skill_match["coverage"]),
        float(tfidf["score"]),
        semantic["score"] if isinstance(semantic["score"], float) else None,
    )

    score_explanation = {
        "method": "Explainable weighted compatibility",
        "components": {
            "skill_coverage": "Unique job skills covered by resume skills",
            "tfidf": "TF-IDF cosine similarity between resume and job text",
            "semantic": (
                "Cosine similarity of sentence-transformer embeddings"
                if semantic["status"] == "available"
                else "Unavailable; its original weight is not silently redistributed"
            ),
        },
        "project_weights": compatibility["project_weights"],
        "effective_weights": compatibility["weights"],
        "contributions": compatibility["contributions"],
        "fallback_explanation": compatibility["fallback_explanation"],
        "disclaimer": "This is an explainable compatibility aid, not an ATS score or hiring probability.",
    }

    match = JobMatch(
        resume_id=resume_id,
        job_title=payload.job_title,
        company=payload.company,
        job_description=payload.job_description,
        extracted_job_skills=job_skills,
        matched_skills=skill_match["matched"],
        missing_required_skills=skill_match["missing_required"],
        missing_preferred_skills=skill_match["missing_preferred"],
        missing_unspecified_skills=skill_match["missing_unspecified"],
        partially_matched_skills=skill_match["partially_matched"],
        keyword_matches=tfidf["matched_keywords"],
        missing_keywords=tfidf["missing_keywords"],
        tfidf_score=float(tfidf["score"]),
        semantic_score=semantic["score"] if isinstance(semantic["score"], float) else None,
        skill_coverage_score=float(skill_match["coverage"]),
        final_compatibility_score=float(compatibility["final_score"]),
        scoring_weights={
            "project": compatibility["project_weights"],
            "effective": compatibility["weights"],
            "fallback_explanation": compatibility["fallback_explanation"],
        },
        score_explanation=score_explanation,
        recommendations=build_recommendations(skill_match),
        model_name=semantic["model_name"] if isinstance(semantic["model_name"], str) else None,
        matching_method="TF-IDF and Sentence Transformers" if semantic["status"] == "available" else "TF-IDF with semantic unavailable",
        semantic_status=str(semantic["status"]),
        semantic_error=semantic["error"] if isinstance(semantic["error"], str) else None,
    )
    db.add(match)
    db.commit()
    db.refresh(match)
    return JobMatchResponse.model_validate(match)


@router.get("/resumes/{resume_id}/matches", response_model=list[JobMatchResponse])
def list_job_matches(
    resume_id: str,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[JobMatchResponse]:
    _get_resume(db, resume_id)
    matches = (
        db.query(JobMatch)
        .filter(JobMatch.resume_id == resume_id)
        .order_by(JobMatch.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [JobMatchResponse.model_validate(match) for match in matches]


@router.get("/job-matches/{match_id}", response_model=JobMatchResponse)
def get_job_match(match_id: str, db: Session = Depends(get_db)) -> JobMatchResponse:
    match = db.get(JobMatch, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Job match not found.")
    return JobMatchResponse.model_validate(match)


@router.delete("/job-matches/{match_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_match(match_id: str, db: Session = Depends(get_db)) -> None:
    match = db.get(JobMatch, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Job match not found.")
    db.delete(match)
    db.commit()
