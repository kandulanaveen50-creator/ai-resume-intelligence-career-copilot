import zipfile
from pathlib import Path
from typing import Any

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph
from lxml.etree import XMLSyntaxError

from app.extraction.errors import DocumentExtractionError
from app.extraction.types import DocumentText


def _paragraph_text(paragraph: Paragraph) -> str:
    text = paragraph.text.strip()
    if not text:
        return ""
    style_name = paragraph.style.name.casefold() if paragraph.style else ""
    if style_name.startswith("heading") or style_name == "title":
        return f"\n{text}\n"
    if "list" in style_name or "bullet" in style_name:
        return f"• {text}"
    return text


def _table_text(table: Table) -> str:
    rows = []
    for row in table.rows:
        cells = [" ".join(paragraph.text.strip() for paragraph in cell.paragraphs).strip()
                 for cell in row.cells]
        if any(cells):
            rows.append(" | ".join(cells))
    return "\n".join(rows)


def extract_docx(path: Path) -> DocumentText:
    try:
        document = Document(path)
        content: list[str] = []
        paragraph_count = 0
        table_count = 0
        for child in document.element.body.iterchildren():
            if isinstance(child, CT_P):
                paragraph = _paragraph_text(Paragraph(child, document))
                if paragraph:
                    content.append(paragraph)
                    paragraph_count += 1
            elif isinstance(child, CT_Tbl):
                table = _table_text(Table(child, document))
                if table:
                    content.append(table)
                    table_count += 1
    except (
        PackageNotFoundError,
        zipfile.BadZipFile,
        XMLSyntaxError,
        KeyError,
        OSError,
        ValueError,
    ) as exc:
        raise DocumentExtractionError(
            "malformed_document",
            "The DOCX is invalid or could not be read.",
        ) from exc

    text = "\n".join(content).strip()
    if not text:
        raise DocumentExtractionError(
            "empty_document",
            "The DOCX contains no readable paragraph or table text.",
            {
                "extractor": "python-docx",
                "paragraph_count": 0,
                "table_count": 0,
                "ocr_required": False,
            },
        )

    metadata: dict[str, Any] = {
        "extractor": "python-docx",
        "paragraph_count": paragraph_count,
        "table_count": table_count,
        "extracted_characters": len(text),
        "ocr_required": False,
    }
    return DocumentText(text=text, page_count=None, metadata=metadata)
