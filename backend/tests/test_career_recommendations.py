from app.services.career_recommendation_service import (
    extract_relevant_projects,
    recommend_for_resume,
)
from tests.document_fixtures import scanned_pdf_bytes, valid_pdf_bytes


def test_role_scoring_matches_missing_skills_and_projects() -> None:
    resume_skills = [
        {"name": "Python", "evidence": ["Python project"]},
        {"name": "Machine Learning", "evidence": ["Built an ML model"]},
        {"name": "Scikit-learn", "evidence": ["Trained a model"]},
        {"name": "Git", "evidence": ["Git project"]},
    ]
    text = (
        "Projects:\n"
        "- Machine learning model for customer prediction\n"
        "- Python training and evaluation project"
    )
    recommendations = recommend_for_resume(text, resume_skills, limit=5)
    assert recommendations
    ml_role = next(
        item for item in recommendations
        if item["role_title"] == "Machine Learning Engineer"
    )
    assert ml_role["compatibility_score"] > 0
    assert {"Python", "Machine Learning", "Scikit-learn", "Git"} <= set(
        ml_role["matching_skills"]
    )
    assert "Docker" in ml_role["missing_skills"]
    assert ml_role["learning_roadmap"]
    assert ml_role["reasons"]
    assert ml_role["relevant_projects"]


def test_project_extraction_only_uses_project_evidence() -> None:
    text = (
        "Experience:\n"
        "- Worked on a Python API\n"
        "Projects:\n"
        "- Built a machine learning prediction project\n"
        "Education:\n"
        "- Computer Science"
    )
    projects = extract_relevant_projects(
        text,
        ("machine learning", "model", "python"),
    )
    assert len(projects) == 1
    assert "machine learning" in projects[0].lower()


def test_empty_resume_has_no_role_recommendations() -> None:
    assert recommend_for_resume("", [], limit=5) == []


def test_career_recommendation_api_persists_and_refreshes(client) -> None:
    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "career.pdf",
                valid_pdf_bytes(
                    "Projects:\n"
                    "- Built a machine learning model in Python\n"
                    "Skills: Python, Machine Learning, Scikit-learn, Git."
                ),
                "application/pdf",
            )
        },
    )
    assert upload.status_code == 201
    resume_id = upload.json()["id"]

    before_generation = client.get(
        f"/resumes/{resume_id}/recommendations"
    )
    assert before_generation.status_code == 404

    generated = client.post(f"/resumes/{resume_id}/recommendations")
    assert generated.status_code == 200
    body = generated.json()
    assert body["resume_id"] == resume_id
    assert body["recommendations"]
    assert all(0 <= role["compatibility_score"] <= 100 for role in body["recommendations"])

    fetched = client.get(f"/resumes/{resume_id}/recommendations")
    assert fetched.status_code == 200
    assert fetched.json()["resume_id"] == resume_id
    assert fetched.json()["recommendations"] == body["recommendations"]

    refreshed = client.post(f"/resumes/{resume_id}/recommendations?limit=3")
    assert refreshed.status_code == 200
    assert len(refreshed.json()["recommendations"]) <= 3


def test_career_recommendation_api_invalid_and_empty_resume(client) -> None:
    missing = client.post("/resumes/not-a-real-id/recommendations")
    assert missing.status_code == 404

    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "scanned.pdf",
                scanned_pdf_bytes(),
                "application/pdf",
            )
        },
    )
    assert upload.status_code == 201
    response = client.post(
        f"/resumes/{upload.json()['id']}/recommendations"
    )
    assert response.status_code == 409
    invalid_limit = client.post(
        f"/resumes/{upload.json()['id']}/recommendations?limit=11"
    )
    assert invalid_limit.status_code == 422
