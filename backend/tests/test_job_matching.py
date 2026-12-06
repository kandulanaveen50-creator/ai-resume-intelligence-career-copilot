from app.ml.tfidf_matcher import calculate_tfidf_match
from app.services.job_matching_service import (
    calculate_compatibility,
    calculate_skill_match,
    extract_job_skills,
)
from tests.document_fixtures import valid_pdf_bytes


def test_tfidf_calculates_similarity_and_keyword_difference() -> None:
    result = calculate_tfidf_match(
        "Python developer with FastAPI and SQL experience.",
        "Required: Python, FastAPI, Docker. Preferred: Kubernetes.",
    )
    assert 0.0 <= result["score"] <= 100.0
    assert "python" in result["matched_keywords"]
    assert "docker" in result["missing_keywords"]


def test_empty_or_short_tfidf_is_safe() -> None:
    result = calculate_tfidf_match("", "")
    assert result["score"] == 0.0
    assert result["matched_keywords"] == []


def test_skill_aliases_and_required_preferred_priority() -> None:
    job = "Required: Python and PostgreSQL. Preferred: Docker or Kubernetes."
    job_skills = extract_job_skills(job)
    names = {skill["name"] for skill in job_skills}
    assert "Python" in names
    assert "PostgreSQL" in names
    priority = {skill["name"]: skill["priority"] for skill in job_skills}
    assert priority["Python"] == "required"
    assert priority["Docker"] == "preferred"


def test_technical_names_are_not_confused() -> None:
    job_skills = extract_job_skills("JavaScript, Java, C++, C#, C, SQL and NoSQL")
    names = {skill["name"] for skill in job_skills}
    assert {"JavaScript", "Java", "C++", "C#", "C", "SQL", "NoSQL"}.issubset(names)


def test_skill_match_and_coverage() -> None:
    resume = [{"name": "Python", "evidence": ["Python project"]}]
    job = [
        {"name": "Python", "category": "Programming Languages", "priority": "required", "evidence": ["Python required"], "occurrences": 1, "aliases": []},
        {"name": "Docker", "category": "Cloud", "priority": "required", "evidence": ["Docker required"], "occurrences": 1, "aliases": []},
    ]
    result = calculate_skill_match(resume, job)
    assert result["coverage"] == 50.0
    assert result["matched"][0]["name"] == "Python"
    assert result["missing_required"][0]["name"] == "Docker"


def test_compatibility_fallback_is_explicit() -> None:
    result = calculate_compatibility(50.0, 40.0, None)
    assert result["weights"] == {"skill": 57.14, "tfidf": 42.86, "semantic": 0.0}
    assert "renormalized" in str(result["fallback_explanation"])


def test_preferred_priority_is_detected_across_paragraph_boundaries() -> None:
    job_skills = extract_job_skills(
        "Preferred skills:\nNice to have:\nDocker\n"
    )
    priority = {skill["name"]: skill["priority"] for skill in job_skills}
    assert priority["Docker"] == "preferred"


def test_compatibility_clamps_out_of_range_inputs() -> None:
    result = calculate_compatibility(-20.0, 140.0, 130.0)
    assert result["contributions"]["skill"] == 0.0
    assert result["contributions"]["tfidf"] == 30.0
    assert result["contributions"]["semantic"] == 30.0
    assert result["final_score"] == 60.0


def test_job_match_api_persists_and_retrieves(client, monkeypatch) -> None:
    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "candidate.pdf",
                valid_pdf_bytes("Python developer with FastAPI, SQL and Docker experience."),
                "application/pdf",
            )
        },
    )
    resume_id = upload.json()["id"]
    monkeypatch.setattr(
        "app.api.job_matches.calculate_semantic_match",
        lambda *_args, **_kwargs: {
            "score": 72.0,
            "status": "available",
            "model_name": "all-MiniLM-L6-v2",
            "error": None,
        },
    )
    created = client.post(
        f"/resumes/{resume_id}/matches",
        json={
            "job_title": "Python Developer",
            "company": "Example",
            "job_description": "Required: Python and FastAPI. Preferred: Docker.",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["resume_id"] == resume_id
    assert body["skill_coverage_score"] >= 0.0
    assert body["semantic_score"] == 72.0

    listed = client.get(f"/resumes/{resume_id}/matches")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    dashboard = client.get("/dashboard/summary")
    assert dashboard.status_code == 200
    assert dashboard.json()["recent_job_matches"][0]["id"] == body["id"]
    assert dashboard.json()["recent_job_matches"][0]["resume_filename"] == "candidate.pdf"
    fetched = client.get(f"/job-matches/{body['id']}")
    assert fetched.status_code == 200

    deleted = client.delete(f"/job-matches/{body['id']}")
    assert deleted.status_code == 204


def test_job_match_api_rejects_empty_and_short_description(client) -> None:
    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "candidate.pdf",
                valid_pdf_bytes("Python developer with SQL experience."),
                "application/pdf",
            )
        },
    )
    resume_id = upload.json()["id"]
    for description in ("", "short"):
        response = client.post(
            f"/resumes/{resume_id}/matches",
            json={"job_description": description},
        )
        assert response.status_code == 422


def test_job_match_metadata_combinations_persist_and_appear_in_dashboard(
    client,
    monkeypatch,
) -> None:
    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "metadata.pdf",
                valid_pdf_bytes("Python developer with SQL experience."),
                "application/pdf",
            )
        },
    )
    resume_id = upload.json()["id"]
    monkeypatch.setattr(
        "app.api.job_matches.calculate_semantic_match",
        lambda *_args, **_kwargs: {
            "score": None,
            "status": "disabled",
            "model_name": "all-MiniLM-L6-v2",
            "error": "Sentence Transformer matching is disabled.",
        },
    )

    combinations = [
        ("Senior Python Developer", "Example Corp"),
        ("Backend Engineer", None),
        (None, "Example Corp"),
        (None, None),
    ]

    for title, company in combinations:
        payload = {"job_description": "Required: Python and SQL. Preferred: Docker."}
        if title is not None:
            payload["job_title"] = title
        if company is not None:
            payload["company"] = company

        created = client.post(f"/resumes/{resume_id}/matches", json=payload)
        assert created.status_code == 201
        body = created.json()
        assert body["job_title"] == title
        assert body["company"] == company

    dashboard = client.get("/dashboard/summary")
    assert dashboard.status_code == 200
    recent = dashboard.json()["recent_job_matches"]
    assert len(recent) == 4
    assert recent[0]["job_title"] is None
    assert recent[0]["company"] is None
    assert recent[1]["job_title"] is None
    assert recent[1]["company"] == "Example Corp"
    assert recent[2]["job_title"] == "Backend Engineer"
    assert recent[2]["company"] is None
    assert recent[3]["job_title"] == "Senior Python Developer"
    assert recent[3]["company"] == "Example Corp"
