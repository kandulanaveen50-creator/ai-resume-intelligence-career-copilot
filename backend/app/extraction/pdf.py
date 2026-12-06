from pathlib import Path
from typing import Any

import pymupdf

from app.extraction.errors import DocumentExtractionError
from app.extraction.types import DocumentText

MIN_EXTRACTABLE_CHARACTERS = 20


def extract_pdf(path: Path) -> DocumentText:
    try:
        document = pymupdf.open(path)
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, OSError, ValueError) as exc:
        raise DocumentExtractionError(
            "malformed_document",
            "The PDF is malformed or could not be opened.",
        ) from exc

    try:
        if document.needs_pass:
            raise DocumentExtractionError(
                "password_protected",
                "The PDF is password-protected and cannot be processed.",
                {"page_count": len(document)},
            )

        page_count = len(document)
        if page_count == 0:
            raise DocumentExtractionError(
                "empty_document",
                "The PDF contains no pages.",
                {"page_count": 0, "ocr_required": False},
            )

        page_texts: list[str] = []
        image_count = 0
        drawing_count = 0
        for page in document:
            page_texts.append(page.get_text("text", sort=True).strip())
            image_count += len(page.get_images(full=True))
            drawing_count += len(page.get_drawings())

        text = "\n\n".join(page_text for page_text in page_texts if page_text)
        extracted_characters = len(text.strip())
        metadata: dict[str, Any] = {
            "extractor": "PyMuPDF",
            "page_count": page_count,
            "image_count": image_count,
            "drawing_count": drawing_count,
            "extracted_characters": extracted_characters,
            "ocr_required": False,
        }

        if extracted_characters < MIN_EXTRACTABLE_CHARACTERS:
            if extracted_characters == 0 and image_count == 0 and drawing_count == 0:
                raise DocumentExtractionError(
                    "empty_document",
                    "The PDF pages contain no text or visible content.",
                    metadata,
                )
            metadata["ocr_required"] = True
            code = "ocr_required" if extracted_characters == 0 else "insufficient_text"
            raise DocumentExtractionError(
                code,
                "The PDF contains too little selectable text to analyze. "
                "It may be scanned or image-only; OCR is required and is not configured.",
                metadata,
            )

        return DocumentText(text=text, page_count=page_count, metadata=metadata)
    except DocumentExtractionError:
        raise
    except (OSError, RuntimeError, ValueError) as exc:
        raise DocumentExtractionError(
            "malformed_document",
            "The PDF could not be read while extracting its text.",
        ) from exc
    finally:
        document.close()
