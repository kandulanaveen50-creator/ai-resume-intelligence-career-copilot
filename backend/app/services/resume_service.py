import logging
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.models.resume import Resume
from app.utils.file_validation import (
    FileValidationError,
    validate_content_type,
    validate_docx,
    validate_extension,
    validate_pdf_header,
)

logger = logging.getLogger(__name__)


class ResumeNotFoundError(LookupError):
    pass


class ResumeStorageError(RuntimeError):
    pass


def _workspace_storage_bytes(db: Session) -> int:
    try:
        return int(
            db.scalar(select(func.coalesce(func.sum(Resume.size_bytes), 0))) or 0
        )
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not check workspace storage usage")
        raise ResumeStorageError("Could not verify workspace storage capacity.") from exc


async def create_resume(db: Session, file: UploadFile) -> Resume:
    settings = get_settings()
    original_filename, extension = validate_extension(
        file.filename,
        settings.allowed_extensions,
    )
    mime_type = validate_content_type(file, extension)

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    max_storage_bytes = settings.max_storage_size_mb * 1024 * 1024
    current_storage_bytes = _workspace_storage_bytes(db)
    if current_storage_bytes >= max_storage_bytes:
        raise FileValidationError(
            f"Workspace storage has reached its {settings.max_storage_size_mb} MB limit."
        )

    upload_dir = settings.upload_dir
    upload_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid4().hex}{extension}"
    stored_path = upload_dir / stored_filename
    size_bytes = 0

    try:
        with stored_path.open("xb") as output:
            while chunk := await file.read(1024 * 1024):
                size_bytes += len(chunk)
                if size_bytes > max_bytes:
                    raise FileValidationError(
                        f"File exceeds the {settings.max_upload_size_mb} MB upload limit."
                    )
                if current_storage_bytes + size_bytes > max_storage_bytes:
                    raise FileValidationError(
                        "Upload would exceed the configured workspace storage limit "
                        f"of {settings.max_storage_size_mb} MB."
                    )
                output.write(chunk)
    except FileValidationError:
        stored_path.unlink(missing_ok=True)
        raise
    except OSError as exc:
        stored_path.unlink(missing_ok=True)
        logger.exception("Could not store uploaded resume")
        raise ResumeStorageError("Could not store the uploaded resume.") from exc

    if size_bytes == 0:
        stored_path.unlink(missing_ok=True)
        raise FileValidationError("The uploaded file is empty.")

    try:
        if extension == ".pdf":
            validate_pdf_header(stored_path)
        else:
            validate_docx(stored_path)
    except FileValidationError:
        stored_path.unlink(missing_ok=True)
        raise

    try:
        current_storage_bytes = _workspace_storage_bytes(db)
    except ResumeStorageError:
        stored_path.unlink(missing_ok=True)
        raise
    if current_storage_bytes + size_bytes > max_storage_bytes:
        stored_path.unlink(missing_ok=True)
        raise FileValidationError(
            "Upload would exceed the configured workspace storage limit "
            f"of {settings.max_storage_size_mb} MB."
        )

    resume = Resume(
        original_filename=original_filename,
        stored_filename=stored_filename,
        file_type=extension.lstrip("."),
        mime_type=mime_type,
        size_bytes=size_bytes,
        status="uploaded",
    )

    try:
        db.add(resume)
        db.commit()
        db.refresh(resume)
        return resume
    except SQLAlchemyError as exc:
        db.rollback()
        stored_path.unlink(missing_ok=True)
        logger.exception("Could not persist uploaded resume")
        raise ResumeStorageError("Could not save the resume record.") from exc


def list_resumes(db: Session, limit: int, offset: int) -> list[Resume]:
    statement = (
        select(Resume)
        .options(selectinload(Resume.extraction))
        .order_by(Resume.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement).all())


def get_resume(db: Session, resume_id: str) -> Resume:
    resume = db.scalar(
        select(Resume)
        .options(selectinload(Resume.extraction))
        .where(Resume.id == resume_id)
    )
    if resume is None:
        raise ResumeNotFoundError("Resume not found.")
    return resume


def delete_resume(db: Session, resume_id: str) -> None:
    resume = get_resume(db, resume_id)
    settings = get_settings()
    stored_path = settings.upload_dir / resume.stored_filename

    try:
        stored_path.unlink(missing_ok=True)
    except OSError as exc:
        logger.exception("Could not securely delete resume file")
        raise ResumeStorageError("Could not delete the uploaded resume file.") from exc

    try:
        db.delete(resume)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Could not delete resume database record")
        raise ResumeStorageError("Could not delete the resume record.") from exc
