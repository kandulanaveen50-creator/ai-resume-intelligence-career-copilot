from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.resume import (
    ResumeExtractionResponse,
    ResumeProcessingStatusResponse,
    ResumeResponse,
    ResumeSkillsResponse,
)
from app.services.extraction_service import process_resume_extraction
from app.services.resume_service import (
    ResumeNotFoundError,
    ResumeStorageError,
    create_resume,
    delete_resume,
    get_resume,
    list_resumes,
)
from app.utils.file_validation import FileValidationError

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ResumeResponse:
    try:
        resume = await create_resume(db, file)
        process_resume_extraction(db, resume)
        return ResumeResponse.model_validate(resume)
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ResumeStorageError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/{resume_id}/extraction", response_model=ResumeExtractionResponse)
def get_resume_extraction_result(
    resume_id: str,
    db: Session = Depends(get_db),
) -> ResumeExtractionResponse:
    try:
        resume = get_resume(db, resume_id)
    except ResumeNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    extraction = resume.extraction
    if extraction is None:
        raise HTTPException(
            status_code=409,
            detail="Resume extraction has not been processed yet.",
        )
    return ResumeExtractionResponse.model_validate(extraction)


@router.get("/{resume_id}/skills", response_model=ResumeSkillsResponse)
def get_resume_skills(
    resume_id: str,
    db: Session = Depends(get_db),
) -> ResumeSkillsResponse:
    try:
        resume = get_resume(db, resume_id)
    except ResumeNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    extraction = resume.extraction
    if extraction is None:
        raise HTTPException(
            status_code=409,
            detail="Resume extraction has not been processed yet.",
        )
    return ResumeSkillsResponse(
        resume_id=resume_id,
        processing_status=extraction.processing_status,
        skills=extraction.skills,
        total_skills=len(extraction.skills),
        error_code=extraction.error_code,
        error_message=extraction.error_message,
    )


@router.get(
    "/{resume_id}/processing",
    response_model=ResumeProcessingStatusResponse,
)
def get_resume_processing_status(
    resume_id: str,
    db: Session = Depends(get_db),
) -> ResumeProcessingStatusResponse:
    try:
        resume = get_resume(db, resume_id)
    except ResumeNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    extraction = resume.extraction
    if extraction is None:
        return ResumeProcessingStatusResponse(
            resume_id=resume_id,
            processing_status="pending",
        )
    return ResumeProcessingStatusResponse(
        resume_id=resume_id,
        processing_status=extraction.processing_status,
        error_code=extraction.error_code,
        error_message=extraction.error_message,
        page_count=extraction.page_count,
        extraction_metadata=extraction.extraction_metadata,
        created_at=extraction.created_at,
        updated_at=extraction.updated_at,
    )


@router.get("", response_model=list[ResumeResponse])
def get_resumes(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ResumeResponse]:
    return [
        ResumeResponse.model_validate(resume)
        for resume in list_resumes(db, limit, offset)
    ]


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume_by_id(
    resume_id: str,
    db: Session = Depends(get_db),
) -> ResumeResponse:
    try:
        return ResumeResponse.model_validate(get_resume(db, resume_id))
    except ResumeNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_resume(
    resume_id: str,
    db: Session = Depends(get_db),
) -> None:
    try:
        delete_resume(db, resume_id)
    except ResumeNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ResumeStorageError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
