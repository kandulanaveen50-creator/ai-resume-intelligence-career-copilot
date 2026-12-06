import pytest

from app.extraction.docx import extract_docx
from app.extraction.errors import DocumentExtractionError
from app.extraction.pdf import extract_pdf
from app.nlp.preprocessing import preprocess_text, tokenize
from app.nlp.skills import extract_skills
from tests.document_fixtures import (
    empty_docx_bytes,
    malformed_docx_xml_bytes,
    sample_resume_skill_sections_text,
    scanned_pdf_bytes,
    valid_docx_bytes,
    valid_pdf_bytes,
)


def test_pdf_extraction_preserves_multiple_pages(tmp_path) -> None:
    path = tmp_path / "resume.pdf"
    path.write_bytes(
        valid_pdf_bytes(
            "Python developer with Machine Learning experience.",
            "Built FastAPI services with PostgreSQL.",
        )
    )

    result = extract_pdf(path)

    assert result.page_count == 2
    assert "Python developer" in result.text
    assert "FastAPI services" in result.text
    assert "\n\n" in result.text
    assert result.metadata["extracted_characters"] > 20


def test_pdf_extraction_reports_password_protection(tmp_path) -> None:
    path = tmp_path / "protected.pdf"
    path.write_bytes(valid_pdf_bytes("Confidential resume text.", encrypted=True))

    with pytest.raises(DocumentExtractionError) as error:
        extract_pdf(path)

    assert error.value.code == "password_protected"


def test_pdf_extraction_distinguishes_empty_and_scanned_documents(tmp_path) -> None:
    empty_path = tmp_path / "empty.pdf"
    empty_path.write_bytes(valid_pdf_bytes())
    with pytest.raises(DocumentExtractionError) as empty_error:
        extract_pdf(empty_path)
    assert empty_error.value.code == "empty_document"

    scanned_path = tmp_path / "scanned.pdf"
    scanned_path.write_bytes(scanned_pdf_bytes())
    with pytest.raises(DocumentExtractionError) as scanned_error:
        extract_pdf(scanned_path)
    assert scanned_error.value.code == "ocr_required"
    assert scanned_error.value.metadata["ocr_required"] is True


def test_pdf_extraction_reports_malformed_documents(tmp_path) -> None:
    path = tmp_path / "malformed.pdf"
    path.write_bytes(b"%PDF-1.4\nnot a valid PDF body")

    with pytest.raises(DocumentExtractionError) as error:
        extract_pdf(path)

    assert error.value.code == "malformed_document"


def test_docx_extraction_preserves_headings_bullets_and_tables(tmp_path) -> None:
    path = tmp_path / "resume.docx"
    path.write_bytes(valid_docx_bytes())

    result = extract_docx(path)

    assert "Technical Skills" in result.text
    assert "Python, Machine Learning, and FastAPI" in result.text
    assert "• Built resume analysis services" in result.text
    assert "Database | PostgreSQL" in result.text
    assert result.metadata["paragraph_count"] >= 2
    assert result.metadata["table_count"] == 1
    assert result.page_count is None


@pytest.mark.parametrize(
    "contents",
    [b"not a DOCX", empty_docx_bytes(), malformed_docx_xml_bytes()],
    ids=["corrupt-docx", "empty-docx", "corrupt-docx-xml"],
)
def test_docx_extraction_reports_invalid_or_empty_documents(tmp_path, contents: bytes) -> None:
    path = tmp_path / "invalid.docx"
    path.write_bytes(contents)

    with pytest.raises(DocumentExtractionError) as error:
        extract_docx(path)

    assert error.value.code in {"malformed_document", "empty_document"}


def test_preprocessing_preserves_raw_text_and_technical_terms() -> None:
    original = "Python   AND\tC++\r\n\r\n.NET  Node.js CI/CD SQL AWS"

    result = preprocess_text(original)

    assert result.original_text == original
    assert result.cleaned_text == "Python AND C++\n\n.NET Node.js CI/CD SQL AWS"
    assert result.matching_text == result.cleaned_text.casefold()
    assert {"C++", ".NET", "Node.js", "CI/CD", "SQL", "AWS"}.issubset(
        result.tokens_without_stop_words
    )
    assert tokenize("Python and SQL", remove_stop_words=True) == ["Python", "SQL"]


def test_skill_matching_is_explainable_contextual_and_duplicate_free() -> None:
    text = (
        "Programming Languages: Python, Python, C, C++, C#, .NET, Node.js, Go, R\n"
        "Skills: Scikit-learn, SQL, CI/CD"
    )

    matches = {skill.name: skill for skill in extract_skills(text)}

    assert matches["Python"].occurrences == 2
    assert matches["Python"].evidence == [text.splitlines()[0]]
    assert {"C", "C++", "C#", ".NET", "Node.js", "Go", "R", "SQL", "CI/CD"} <= matches.keys()
    assert matches["Scikit-learn"].aliases == []
    assert "JavaScript" not in matches


def test_skill_matching_rejects_ambiguous_short_terms_and_substrings() -> None:
    text = (
        "I like to go to market. C is a grade. R is a variable. "
        "NoSQL is used with PostgreSQL."
    )

    names = {skill.name for skill in extract_skills(text)}

    assert "Go" not in names
    assert "C" not in names
    assert "R" not in names
    assert "SQL" not in names
    assert "PostgreSQL" in names


def test_skill_matching_covers_uploaded_resume_section_structure() -> None:
    matches = {
        skill.name: skill
        for skill in extract_skills(sample_resume_skill_sections_text())
    }
    expected = {
        "Python",
        "C",
        "C++",
        "Java",
        "R",
        "SQL",
        "JavaScript",
        "Artificial Intelligence",
        "Machine Learning",
        "NumPy",
        "Pandas",
        "Scikit-learn",
        "Matplotlib",
        "HTML",
        "CSS",
        "Git",
        "GitHub",
        "Reinforcement Learning",
        "Data Structures",
        "Algorithms",
    }

    assert expected <= matches.keys()
    assert {"Go", "TensorFlow", "PyTorch", "AWS"}.isdisjoint(matches)
    assert matches["SQL"].occurrences == 1
    assert any("Database: SQL" in snippet for snippet in matches["SQL"].evidence)
    assert all(
        snippet.strip()
        for skill in matches.values()
        for snippet in skill.evidence
    )


def test_skill_aliases_and_overlaps_have_single_explainable_counts() -> None:
    matches = {
        skill.name: skill
        for skill in extract_skills(
            "Skills: AI, Artificial Intelligence, ML, Machine Learning, "
            "C, C++, Java, JavaScript, JavaScript, Node.js"
        )
    }

    assert matches["Artificial Intelligence"].occurrences == 2
    assert matches["Artificial Intelligence"].aliases == ["AI"]
    assert matches["Machine Learning"].occurrences == 2
    assert matches["Machine Learning"].aliases == ["ML"]
    assert matches["C"].occurrences == 1
    assert matches["C++"].occurrences == 1
    assert matches["Java"].occurrences == 1
    assert matches["JavaScript"].occurrences == 2
    assert matches["Node.js"].occurrences == 1
    assert "AI" not in matches
    assert "ML" not in matches

    overlapping_only = {
        skill.name for skill in extract_skills("Skills: AI/ML, C++, JavaScript")
    }
    assert {"Artificial Intelligence", "Machine Learning", "C++", "JavaScript"} <= (
        overlapping_only
    )
    assert {"C", "Java"}.isdisjoint(overlapping_only)


def test_short_skills_use_explicit_sections_and_reject_unrelated_text() -> None:
    matches = {
        skill.name: skill
        for skill in extract_skills(
            "\uFFFD Programming Languages: C, R, Go\n"
            "\uFFFD Tech Stack: C, R, Go\n"
            "We can go to market. C is a grade. R is a variable. "
            "Go was on leave. React and random words are not C or R."
        )
    }

    assert matches["C"].occurrences == 2
    assert matches["R"].occurrences == 2
    assert matches["Go"].occurrences == 2


def test_sql_matches_database_labels_without_substring_or_injection_false_positives() -> None:
    matches = extract_skills(
        "\uFFFD Database: SQL\n"
        "NoSQL and PostgreSQL are separate terms. SQL injection is not a skill mention."
    )

    sql = next(skill for skill in matches if skill.name == "SQL")
    assert sql.occurrences == 1
    assert "Database: SQL" in sql.evidence[0]
    assert "PostgreSQL" in {skill.name for skill in matches}
