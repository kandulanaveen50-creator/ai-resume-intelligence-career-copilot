import io
import zipfile

import pymupdf
from docx import Document


def valid_pdf_bytes(*page_texts: str, encrypted: bool = False) -> bytes:
    document = pymupdf.open()
    for text in page_texts or ("",):
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
    if encrypted:
        contents = document.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw="owner",
            user_pw="secret",
        )
    else:
        contents = document.tobytes()
    document.close()
    return contents


def scanned_pdf_bytes() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    image = pymupdf.Pixmap(
        pymupdf.csRGB,
        pymupdf.IRect(0, 0, 10, 10),
        False,
    )
    image.clear_with(255)
    page.insert_image(pymupdf.Rect(72, 72, 172, 172), pixmap=image)
    contents = document.tobytes()
    document.close()
    return contents


def valid_docx_bytes() -> bytes:
    document = Document()
    document.add_heading("Technical Skills", level=1)
    document.add_paragraph("Python, Machine Learning, and FastAPI")
    bullet = document.add_paragraph("Built resume analysis services")
    bullet.style = "List Bullet"
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Database"
    table.cell(0, 1).text = "PostgreSQL"
    table.cell(1, 0).text = "Cloud"
    table.cell(1, 1).text = "AWS"
    output = io.BytesIO()
    document.save(output)
    return output.getvalue()


def empty_docx_bytes() -> bytes:
    output = io.BytesIO()
    Document().save(output)
    return output.getvalue()


def malformed_docx_xml_bytes() -> bytes:
    source = zipfile.ZipFile(io.BytesIO(valid_docx_bytes()))
    output = io.BytesIO()
    with source, zipfile.ZipFile(output, "w") as archive:
        for item in source.infolist():
            contents = source.read(item.filename)
            if item.filename == "word/document.xml":
                contents = b"<broken"
            archive.writestr(item, contents)
    return output.getvalue()


def sample_resume_skill_sections_text() -> str:
    return "\n".join(
        (
            "Motivated B.E. Artificial Intelligence & Machine Learning student.",
            "\uFFFD Programming Languages: Python, C, C++, Java, R",
            "\uFFFD AI/ML: Machine Learning, NumPy, Pandas, Scikit-learn, Matplotlib",
            "\uFFFD Web Technologies: HTML, CSS, JavaScript",
            "\uFFFD  Database: SQL",
            "\uFFFD Tools: Git, GitHub",
            "\uFFFD Concepts: Data Structures, Networking, Problem Solving",
            "\uFFFD Tech Stack: Python, Multi-Agent Systems, Reinforcement Learning",
            "\uFFFD Tech Stack: Python, AI, Optimization Algorithms",
        )
    )
