from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models.career_recommendation import CareerRecommendation
from app.models.interview_preparation import InterviewPreparation
from app.models.job_match import JobMatch
from app.models.resume import Resume
from app.models.resume_extraction import ResumeExtraction
from app.models.resume_improvement import ResumeImprovement
from tests.document_fixtures import valid_docx_bytes, valid_pdf_bytes


def test_upload_pdf(client) -> None:
    response = client.post(
        "/resumes/upload",
        files={
            "file": (
                "candidate.pdf",
                valid_pdf_bytes("Python developer with Machine Learning and FastAPI experience."),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["original_filename"] == "candidate.pdf"
    assert body["file_type"] == "pdf"
    assert body["mime_type"] == "application/pdf"
    assert body["size_bytes"] > 0
    assert body["status"] == "uploaded"
    assert body["processing_status"] == "completed"


def test_upload_docx(client) -> None:
    response = client.post(
        "/resumes/upload",
        files={
            "file": (
                "candidate.docx",
                valid_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert response.status_code == 201
    assert response.json()["file_type"] == "docx"
    assert response.json()["processing_status"] == "completed"
    extraction = client.get(f"/resumes/{response.json()['id']}/extraction")
    assert extraction.status_code == 200
    assert "PostgreSQL" in extraction.json()["extracted_text"]


def test_reject_empty_file(client) -> None:
    response = client.post(
        "/resumes/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_reject_corrupted_pdf(client) -> None:
    response = client.post(
        "/resumes/upload",
        files={"file": ("broken.pdf", b"not a pdf", "application/pdf")},
    )

    assert response.status_code == 400
    assert "pdf" in response.json()["detail"].lower()


def test_reject_corrupted_docx(client) -> None:
    response = client.post(
        "/resumes/upload",
        files={"file": ("broken.docx", b"not a zip", "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "docx" in response.json()["detail"].lower()


def test_reject_unsupported_extension(client) -> None:
    response = client.post(
        "/resumes/upload",
        files={"file": ("candidate.txt", b"plain text", "text/plain")},
    )

    assert response.status_code == 400
    assert "unsupported" in response.json()["detail"].lower()


def test_safe_filename_rejects_platform_separator_traversal(client) -> None:
    response = client.post(
        "/resumes/upload",
        files={
            "file": (
                "..\\..\\candidate.pdf",
                valid_pdf_bytes("Python developer."),
                "application/pdf",
            )
        },
    )
    assert response.status_code == 201
    assert response.json()["original_filename"] == "candidate.pdf"


def test_reject_content_type_mismatch(client) -> None:
    response = client.post(
        "/resumes/upload",
        files={"file": ("candidate.pdf", b"%PDF-1.4\n%%EOF", "text/plain")},
    )

    assert response.status_code == 400
    assert "content type" in response.json()["detail"].lower()


def test_reject_file_over_size_limit(client) -> None:
    settings = get_settings()
    original_limit = settings.max_upload_size_mb
    settings.max_upload_size_mb = 1
    try:
        response = client.post(
            "/resumes/upload",
            files={
                "file": (
                    "large.pdf",
                    b"%PDF-" + (b"x" * (1024 * 1024)),
                    "application/pdf",
                )
            },
        )
    finally:
        settings.max_upload_size_mb = original_limit

    assert response.status_code == 400
    assert "1 mb" in response.json()["detail"].lower()


def test_reject_upload_when_workspace_storage_limit_is_reached(client) -> None:
    settings = get_settings()
    original_limit = settings.max_storage_size_mb
    settings.max_storage_size_mb = 1
    try:
        with SessionLocal() as db:
            db.add(
                Resume(
                    original_filename="existing.pdf",
                    stored_filename="existing.pdf",
                    file_type="pdf",
                    mime_type="application/pdf",
                    size_bytes=1024 * 1024,
                    status="uploaded",
                )
            )
            db.commit()

        response = client.post(
            "/resumes/upload",
            files={
                "file": (
                    "additional.pdf",
                    valid_pdf_bytes("Python developer."),
                    "application/pdf",
                )
            },
        )
    finally:
        settings.max_storage_size_mb = original_limit

    assert response.status_code == 400
    assert "workspace storage" in response.json()["detail"].lower()


def test_list_get_and_delete_resume(client) -> None:
    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "candidate.pdf",
                valid_pdf_bytes("Python developer with SQL and Docker experience."),
                "application/pdf",
            )
        },
    )
    resume_id = upload.json()["id"]

    listed = client.get("/resumes")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    fetched = client.get(f"/resumes/{resume_id}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == resume_id

    deleted = client.delete(f"/resumes/{resume_id}")
    assert deleted.status_code == 204

    missing = client.get(f"/resumes/{resume_id}")
    assert missing.status_code == 404


def test_multiple_resumes_keep_extractions_matches_and_analyses_independent(
    client,
    monkeypatch,
) -> None:
    first_upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "python-resume.pdf",
                valid_pdf_bytes("Python developer with FastAPI and SQL experience."),
                "application/pdf",
            )
        },
    )
    second_upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "java-resume.docx",
                valid_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert first_upload.status_code == second_upload.status_code == 201
    first_id = first_upload.json()["id"]
    second_id = second_upload.json()["id"]
    assert first_id != second_id

    listed = client.get("/resumes?limit=1&offset=0")
    next_page = client.get("/resumes?limit=1&offset=1")
    listed_ids = {listed.json()[0]["id"], next_page.json()[0]["id"]}
    assert listed.status_code == next_page.status_code == 200
    assert listed_ids == {first_id, second_id}

    first_extraction = client.get(f"/resumes/{first_id}/extraction").json()
    second_extraction = client.get(f"/resumes/{second_id}/extraction").json()
    assert first_extraction["resume_id"] == first_id
    assert second_extraction["resume_id"] == second_id
    assert "FastAPI" in first_extraction["extracted_text"]
    assert "PostgreSQL" in second_extraction["extracted_text"]
    assert first_extraction["skills"] != second_extraction["skills"]

    monkeypatch.setattr(
        "app.api.job_matches.calculate_semantic_match",
        lambda *_args, **_kwargs: {
            "score": None,
            "status": "disabled",
            "model_name": None,
            "error": None,
        },
    )
    first_match = client.post(
        f"/resumes/{first_id}/matches",
        json={"job_description": "Required: Python and FastAPI experience."},
    )
    second_match = client.post(
        f"/resumes/{second_id}/matches",
        json={"job_description": "Required: Java and PostgreSQL experience."},
    )
    assert first_match.status_code == second_match.status_code == 201
    assert first_match.json()["resume_id"] == first_id
    assert second_match.json()["resume_id"] == second_id

    for resume_id in (first_id, second_id):
        assert client.post(f"/resumes/{resume_id}/improvement").status_code == 200
        assert client.post(f"/resumes/{resume_id}/recommendations").status_code == 200
        assert client.post(
            f"/resumes/{resume_id}/interview-preparation",
            json={"category": "technical"},
        ).status_code == 200

    deleted = client.delete(f"/resumes/{first_id}")
    assert deleted.status_code == 204
    assert client.get(f"/resumes/{first_id}").status_code == 404
    assert client.get(f"/job-matches/{first_match.json()['id']}").status_code == 404
    assert client.get(f"/resumes/{second_id}/extraction").status_code == 200
    assert client.get(f"/resumes/{second_id}/matches").json()[0]["id"] == second_match.json()["id"]
    assert client.get(f"/resumes/{second_id}/improvement").status_code == 200
    assert client.get(f"/resumes/{second_id}/recommendations").status_code == 200
    assert client.get(f"/resumes/{second_id}/interview-preparation").status_code == 200

    with SessionLocal() as db:
        assert db.get(ResumeExtraction, first_id) is None
        assert db.get(JobMatch, first_match.json()["id"]) is None
        assert db.get(ResumeImprovement, first_id) is None
        assert db.get(CareerRecommendation, first_id) is None
        assert db.get(InterviewPreparation, first_id) is None
        assert db.get(ResumeExtraction, second_id) is not None
        assert db.get(JobMatch, second_match.json()["id"]) is not None
        assert db.get(ResumeImprovement, second_id) is not None
        assert db.get(CareerRecommendation, second_id) is not None
        assert db.get(InterviewPreparation, second_id) is not None


def test_unknown_resume_returns_404(client) -> None:
    response = client.get("/resumes/not-a-real-id")

    assert response.status_code == 404


def test_dashboard_summary_reports_persisted_resume_and_skills(client) -> None:
    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "candidate.pdf",
                valid_pdf_bytes("Python developer with SQL and FastAPI experience."),
                "application/pdf",
            )
        },
    )
    assert upload.status_code == 201

    response = client.get("/dashboard/summary")

    assert response.status_code == 200
    body = response.json()
    assert body["total_resumes"] == 1
    assert body["latest_resume"]["original_filename"] == "candidate.pdf"
    assert body["processing_counts"]["completed"] == 1
    assert {skill["name"] for skill in body["latest_resume_skills"]} >= {
        "Python",
        "SQL",
        "FastAPI",
    }
    assert body["recent_job_matches"] == []
