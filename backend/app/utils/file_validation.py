import zipfile
from pathlib import Path

from fastapi import UploadFile


class FileValidationError(ValueError):
    pass


def safe_filename(filename: str | None) -> str:
    if not filename:
        raise FileValidationError("A file name is required.")
    normalized = filename.replace("\\", "/")
    safe_name = normalized.rsplit("/", 1)[-1].strip()
    if "\x00" in safe_name:
        raise FileValidationError("Invalid file name.")
    if not safe_name or safe_name in {".", ".."}:
        raise FileValidationError("Invalid file name.")
    return safe_name


def validate_extension(filename: str | None, allowed_extensions: set[str]) -> tuple[str, str]:
    safe_name = safe_filename(filename)
    extension = Path(safe_name).suffix.lower()
    if extension not in allowed_extensions:
        allowed = ", ".join(sorted(allowed_extensions))
        raise FileValidationError(f"Unsupported file type. Allowed types: {allowed}.")
    return safe_name, extension


def validate_pdf_header(file_path: Path) -> None:
    with file_path.open("rb") as file:
        header = file.read(5)
    if header != b"%PDF-":
        raise FileValidationError("The uploaded PDF is invalid or corrupted.")


def validate_docx(file_path: Path) -> None:
    try:
        if not zipfile.is_zipfile(file_path):
            raise FileValidationError("The uploaded DOCX is invalid or corrupted.")
        with zipfile.ZipFile(file_path) as archive:
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                raise FileValidationError("The uploaded DOCX is invalid or corrupted.")
            total_uncompressed = sum(info.file_size for info in archive.infolist())
            if total_uncompressed > 100 * 1024 * 1024:
                raise FileValidationError(
                    "The uploaded DOCX exceeds the safe decompressed size limit."
                )
            if any(info.file_size > 50 * 1024 * 1024 for info in archive.infolist()):
                raise FileValidationError(
                    "The uploaded DOCX contains an unsafe archive entry."
                )
    except (zipfile.BadZipFile, OSError) as exc:
        raise FileValidationError("The uploaded DOCX is invalid or corrupted.") from exc


def validate_content_type(file: UploadFile, extension: str) -> str:
    expected = (
        "application/pdf"
        if extension == ".pdf"
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    if file.content_type not in {expected, "application/octet-stream"}:
        raise FileValidationError(
            "The uploaded file content type does not match the file type."
        )
    return expected
