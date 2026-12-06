from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.extraction.docx import extract_docx
from app.extraction.errors import DocumentExtractionError
from app.extraction.pdf import extract_pdf
from app.nlp.preprocessing import PreprocessedText, preprocess_text
from app.nlp.skills import SkillMatch, extract_skills


@dataclass(frozen=True)
class ResumeDocumentExtraction:
    extracted_text: str
    normalized_text: str
    page_count: int | None
    metadata: dict[str, Any]
    preprocessing: PreprocessedText
    skills: list[SkillMatch]


def extract_resume_document(path: Path, file_type: str) -> ResumeDocumentExtraction:
    normalized_type = file_type.casefold().lstrip(".")
    if normalized_type == "pdf":
        document = extract_pdf(path)
    elif normalized_type == "docx":
        document = extract_docx(path)
    else:
        raise DocumentExtractionError(
            "unsupported_type",
            "Only PDF and DOCX resumes can be processed.",
        )

    preprocessing = preprocess_text(document.text)
    if not preprocessing.cleaned_text:
        raise DocumentExtractionError(
            "empty_document",
            "The document contains no readable text.",
            document.metadata,
        )

    skills = extract_skills(preprocessing.cleaned_text)
    metadata = {
        **document.metadata,
        "character_count": len(preprocessing.cleaned_text),
        "word_count": len(preprocessing.tokens),
        "skill_count": len(skills),
        "ocr_required": False,
        "preprocessing": {
            "case_normalized_for_matching": True,
            "stop_words_removed_from_stored_text": False,
        },
    }
    return ResumeDocumentExtraction(
        extracted_text=document.text,
        normalized_text=preprocessing.cleaned_text,
        page_count=document.page_count,
        metadata=metadata,
        preprocessing=preprocessing,
        skills=skills,
    )
