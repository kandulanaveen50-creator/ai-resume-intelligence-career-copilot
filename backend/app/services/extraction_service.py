import logging
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.extraction.errors import DocumentExtractionError
from app.extraction.service import extract_resume_document
from app.models.resume import Resume
from app.models.resume_extraction import ResumeExtraction
from app.services.resume_service import ResumeStorageError

logger = logging.getLogger(__name__)


def process_resume_extraction(db: Session, resume: Resume) -> ResumeExtraction:
    existing = db.get(ResumeExtraction, resume.id)
    if existing is not None:
        resume.extraction = existing
        return existing

    settings = get_settings()
    stored_path = settings.upload_dir / resume.stored_filename
    processed_at = datetime.now(timezone.utc).isoformat()
    try:
        result = extract_resume_document(stored_path, resume.file_type)
        extraction = ResumeExtraction(
            resume_id=resume.id,
            processing_status="completed",
            extracted_text=result.extracted_text,
            normalized_text=result.normalized_text,
            page_count=result.page_count,
            skills=[asdict(skill) for skill in result.skills],
            extraction_metadata={
                **result.metadata,
                "source_type": resume.file_type,
                "processed_at": processed_at,
            },
            error_code=None,
            error_message=None,
            resume=resume,
        )
    except DocumentExtractionError as exc:
        extraction = ResumeExtraction(
            resume_id=resume.id,
            processing_status="failed",
            extracted_text=None,
            normalized_text=None,
            page_count=exc.metadata.get("page_count"),
            skills=[],
            extraction_metadata={
                **exc.metadata,
                "source_type": resume.file_type,
                "processed_at": processed_at,
                "ocr_required": exc.metadata.get("ocr_required", False),
            },
            error_code=exc.code,
            error_message=str(exc),
            resume=resume,
        )

    try:
        db.add(extraction)
        db.commit()
        db.refresh(extraction)
        return extraction
    except IntegrityError as exc:
        db.rollback()
        existing = db.get(ResumeExtraction, resume.id)
        if existing is not None:
            resume.extraction = existing
            return existing
        logger.exception("Could not persist resume extraction")
        raise ResumeStorageError("Could not save resume extraction results.") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not persist resume extraction")
        raise ResumeStorageError("Could not save resume extraction results.") from exc
