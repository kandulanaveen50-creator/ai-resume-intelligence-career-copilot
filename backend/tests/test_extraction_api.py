from sqlalchemy import func, select

from app.database.session import SessionLocal
from app.models.resume import Resume
from app.models.resume_extraction import ResumeExtraction
from app.services.extraction_service import process_resume_extraction
from app.services.resume_service import get_resume
from tests.document_fixtures import (
    scanned_pdf_bytes,
    valid_docx_bytes,
    valid_pdf_bytes,
)


def upload_pdf(client, contents: bytes, filename: str = "candidate.pdf"):
    return client.post(
        "/resumes/upload",
        files={"file": (filename, contents, "application/pdf")},
    )


def test_upload_persists_text_skills_metadata_and_processing_status(client) -> None:
    contents = valid_pdf_bytes(
        "Skills: Python, Python, Machine Learning, C++, .NET, Node.js, Scikit-learn, SQL"
    )

    uploaded = upload_pdf(client, contents)

    assert uploaded.status_code == 201
    resume_id = uploaded.json()["id"]
    assert uploaded.json()["processing_status"] == "completed"

    extraction = client.get(f"/resumes/{resume_id}/extraction")
    assert extraction.status_code == 200
    body = extraction.json()
    assert "Python, Python" in body["extracted_text"]
    assert body["normalized_text"] == body["extracted_text"]
    assert body["page_count"] == 1
    assert body["extraction_metadata"]["extractor"] == "PyMuPDF"
    assert body["total_skills"] >= 6
    skills = {skill["name"]: skill for skill in body["skills"]}
    assert skills["Python"]["occurrences"] == 2
    assert skills["Python"]["evidence"]
    assert "JavaScript" not in skills

    listed_skills = client.get(f"/resumes/{resume_id}/skills")
    assert listed_skills.status_code == 200
    assert listed_skills.json()["total_skills"] == body["total_skills"]

    processing = client.get(f"/resumes/{resume_id}/processing")
    assert processing.status_code == 200
    assert processing.json()["processing_status"] == "completed"
    assert processing.json()["page_count"] == 1


def test_docx_upload_extracts_paragraphs_and_tables(client) -> None:
    uploaded = client.post(
        "/resumes/upload",
        files={
            "file": (
                "candidate.docx",
                valid_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert uploaded.status_code == 201
    body = client.get(f"/resumes/{uploaded.json()['id']}/extraction").json()
    assert "Technical Skills" in body["extracted_text"]
    assert "Database | PostgreSQL" in body["extracted_text"]
    assert body["extraction_metadata"]["table_count"] == 1
    assert {skill["name"] for skill in body["skills"]} >= {
        "Python",
        "Machine Learning",
        "FastAPI",
        "PostgreSQL",
        "AWS",
    }


def test_scanned_pdf_is_persisted_with_ocr_required_error(client) -> None:
    uploaded = upload_pdf(client, scanned_pdf_bytes())

    assert uploaded.status_code == 201
    resume_id = uploaded.json()["id"]
    assert uploaded.json()["processing_status"] == "failed"
    assert "OCR is required" in uploaded.json()["processing_error"]

    extraction = client.get(f"/resumes/{resume_id}/extraction").json()
    assert extraction["processing_status"] == "failed"
    assert extraction["error_code"] == "ocr_required"
    assert extraction["extracted_text"] is None
    assert extraction["extraction_metadata"]["ocr_required"] is True


def test_malformed_pdf_has_a_persisted_failure_state(client) -> None:
    uploaded = upload_pdf(client, b"%PDF-1.4\nnot a valid PDF body")

    assert uploaded.status_code == 201
    assert uploaded.json()["processing_status"] == "failed"
    assert "malformed" in uploaded.json()["processing_error"].lower()

    status = client.get(f"/resumes/{uploaded.json()['id']}/processing")
    assert status.json()["error_code"] == "malformed_document"


def test_extraction_api_filters_blank_evidence_but_keeps_matched_snippets(client) -> None:
    uploaded = upload_pdf(
        client,
        valid_pdf_bytes("Python developer with Django and PostgreSQL services."),
    )
    resume_id = uploaded.json()["id"]

    with SessionLocal() as db:
        extraction = db.get(ResumeExtraction, resume_id)
        assert extraction is not None
        extraction.skills = [
            {
                **skill,
                "evidence": (
                    ["", "   ", "Python developer with Django services."]
                    if skill["name"] == "Python"
                    else skill["evidence"]
                ),
            }
            for skill in extraction.skills
        ]
        db.commit()

    for path in (
        f"/resumes/{resume_id}/extraction",
        f"/resumes/{resume_id}/skills",
    ):
        response = client.get(path)
        assert response.status_code == 200
        skill = next(
            item for item in response.json()["skills"] if item["name"] == "Python"
        )
        assert skill["evidence"] == ["Python developer with Django services."]


def test_processing_is_idempotent_and_resume_delete_cascades(client) -> None:
    uploaded = upload_pdf(client, valid_pdf_bytes("Python with SQL and Docker experience."))
    resume_id = uploaded.json()["id"]

    with SessionLocal() as db:
        resume = get_resume(db, resume_id)
        first = process_resume_extraction(db, resume)
        second = process_resume_extraction(db, resume)
        assert first.resume_id == second.resume_id == resume_id
        count = db.scalar(
            select(func.count())
            .select_from(ResumeExtraction)
            .where(ResumeExtraction.resume_id == resume_id)
        )
        assert count == 1

    deleted = client.delete(f"/resumes/{resume_id}")
    assert deleted.status_code == 204
    with SessionLocal() as db:
        assert db.get(Resume, resume_id) is None
        assert db.get(ResumeExtraction, resume_id) is None


def test_extraction_routes_return_404_for_missing_resume(client) -> None:
    for path in (
        "/resumes/missing/extraction",
        "/resumes/missing/skills",
        "/resumes/missing/processing",
    ):
        assert client.get(path).status_code == 404
