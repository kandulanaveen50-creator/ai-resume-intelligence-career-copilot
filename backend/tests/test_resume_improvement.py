import re

import pytest

from app.schemas.resume_improvement import ResumeImprovementSuggestion
from app.services.resume_improvement_service import analyze_resume_improvements
from tests.document_fixtures import scanned_pdf_bytes, valid_pdf_bytes


def test_improvement_detects_sections_and_applies_fact_preserving_edits() -> None:
    resume_text = (
        "Professional Summary\n"
        "Motivated Python developer.\n"
        "Technical Skills: Python, FastAPI\n"
        "Projects\n"
        "- Worked on a Python API in order to process requests\n"
        "- Built a Python service\n"
        "- Built another Python service\n"
        "Experience\n"
        "- Utilized Python to build a service."
    )
    skills = [
        {
            "name": "Python",
            "aliases": [],
            "evidence": ["Worked on a Python API", "Utilized Python to build a service."],
        },
        {
            "name": "FastAPI",
            "aliases": [],
            "evidence": ["Technical Skills: Python, FastAPI"],
        },
    ]

    report = analyze_resume_improvements(resume_text, skills)
    sections = {section["key"]: section for section in report["sections"]}
    assert sections["professional_summary"]["found"]
    assert sections["technical_skills"]["detected_skills"] == ["Python", "FastAPI"]
    project_suggestions = sections["projects"]["suggestions"]
    categories = {suggestion["category"] for suggestion in project_suggestions}
    assert {"vague_wording", "clarity", "structure", "repeated_wording"} <= categories

    weak_wording = next(
        suggestion for suggestion in project_suggestions
        if suggestion["category"] == "vague_wording"
    )
    assert weak_wording["suggested_text"].startswith("- Contributed to")
    assert "a Python API" in weak_wording["suggested_text"]

    filler = next(
        suggestion for suggestion in project_suggestions
        if suggestion["category"] == "clarity"
    )
    assert "in order to" not in filler["suggested_text"]
    assert "to process requests" in filler["suggested_text"]
    project_guidance = next(
        suggestion for suggestion in project_suggestions
        if suggestion["category"] == "structure"
    )
    assert "Problem addressed" in project_guidance["suggested_text"]
    assert "Not identified in extracted project text" in project_guidance["suggested_text"]


def test_improvement_suggestions_do_not_add_unsupported_facts() -> None:
    original = "- Worked on a Python service for reports."
    report = analyze_resume_improvements(
        f"Projects\n{original}",
        [{"name": "Python", "aliases": [], "evidence": [original]}],
    )
    project_section = next(section for section in report["sections"] if section["key"] == "projects")
    suggestions = project_section["suggestions"]
    weak = next(item for item in suggestions if item["category"] == "vague_wording")
    assert re.findall(r"\d+", weak["suggested_text"]) == []
    assert "Kubernetes" not in weak["suggested_text"]

    guidance = next(item for item in suggestions if item["category"] == "structure")
    assert "Results/outcomes: Not identified in extracted project text." in guidance["suggested_text"]
    assert "[Add a result only if it is verifiable; otherwise omit it.]" in guidance["suggested_text"]
    assert "Kubernetes" not in guidance["suggested_text"]


def test_project_guidance_distinguishes_extracted_fields_from_missing_ones() -> None:
    project_text = (
        "Projects\n"
        "Problem: classify uploaded invoices.\n"
        "- Implemented a parser using Python and FastAPI.\n"
        "Results: Achieved 92% field extraction accuracy."
    )
    report = analyze_resume_improvements(
        project_text,
        [
            {"name": "Python", "aliases": [], "evidence": ["Implemented parser using Python"]},
            {"name": "FastAPI", "aliases": [], "evidence": ["Implemented parser using FastAPI"]},
        ],
    )
    projects = next(section for section in report["sections"] if section["key"] == "projects")
    guidance = next(item for item in projects["suggestions"] if item["category"] == "structure")

    assert projects["original_text"] == project_text.split("Projects\n", maxsplit=1)[1]
    assert "Problem addressed (wording in extracted text" in guidance["suggested_text"]
    assert "Personal contribution (wording in extracted text" in guidance["suggested_text"]
    assert "Technologies detected in project text: Python, FastAPI" in guidance["suggested_text"]
    assert "Methods/implementation details (wording in extracted text" in guidance["suggested_text"]
    assert "Results/outcomes (wording in extracted text; not independently verified)" in guidance["suggested_text"]
    assert "92% field extraction accuracy" in guidance["suggested_text"]
    assert "[Add" not in guidance["suggested_text"]
    assert "92% field extraction accuracy" not in guidance["explanation"]


def test_improvement_reports_missing_sections_without_claiming_resume_facts() -> None:
    report = analyze_resume_improvements(
        "Technical Skills: Python",
        [{"name": "Python", "aliases": [], "evidence": ["Python"]}],
    )
    summary = next(section for section in report["sections"] if section["key"] == "professional_summary")
    assert not summary["found"]
    assert summary["suggestions"][0]["category"] == "section_presence"
    assert "only if relevant information is available" in summary["suggestions"][0]["suggested_text"]
    experience = next(section for section in report["sections"] if section["key"] == "experience_training")
    assert not experience["found"]


def test_improvement_filters_invalid_skill_evidence() -> None:
    report = analyze_resume_improvements(
        "Projects\n- Built Python service for monthly reports.",
        [{
            "name": "Python",
            "aliases": [],
            "evidence": [
                None,
                "",
                "   ",
                "•",
                "\u200b",
                " null ",
                12,
                {"text": "not a snippet"},
                "Built Python service for monthly reports.",
            ],
        }],
    )
    project = next(section for section in report["sections"] if section["key"] == "projects")
    assert project["suggestions"]
    guidance = next(item for item in project["suggestions"] if item["category"] == "structure")
    assert guidance["evidence"] == ["- Built Python service for monthly reports."]
    assert all(
        snippet.strip() and snippet not in {"null", "none", "undefined"}
        for suggestion in project["suggestions"]
        for snippet in suggestion["evidence"]
    )


def test_improvement_response_filters_invalid_persisted_evidence() -> None:
    suggestion = ResumeImprovementSuggestion.model_validate({
        "category": "clarity",
        "severity": "low",
        "original_text": "Used Python.",
        "suggested_text": "Used Python.",
        "explanation": "No factual change.",
        "evidence": [None, "", "  ", "▪", "undefined", 9, " Python is listed. "],
    })
    assert suggestion.evidence == ["Python is listed."]

    empty_evidence = ResumeImprovementSuggestion.model_validate({
        "category": "clarity",
        "severity": "low",
        "original_text": "Used Python.",
        "suggested_text": "Used Python.",
        "explanation": "No factual change.",
        "evidence": [None, "", " ", "•", "\u200b", {"text": "invalid"}],
    })
    assert empty_evidence.evidence == []


@pytest.mark.parametrize(
    "heading",
    [
        "Internship",
        "Industrial Training",
        "Training",
        "Work Experience",
        "Professional Experience",
    ],
)
def test_improvement_recognizes_alternative_experience_headings(heading: str) -> None:
    report = analyze_resume_improvements(
        f"{heading}\nAcme Labs | Software Intern | Jan 2024 - May 2024\n- Used Python.",
        [{"name": "Python", "aliases": [], "evidence": ["Used Python."]}],
    )
    experience = next(section for section in report["sections"] if section["key"] == "experience_training")
    assert experience["found"]
    assert "Software Intern" in experience["original_text"]


def test_improvement_recognizes_unheaded_organization_role_and_date_pattern() -> None:
    report = analyze_resume_improvements(
        "Acme Labs\nData Analyst Intern\nJan 2024 - May 2024",
        [],
    )
    experience = next(section for section in report["sections"] if section["key"] == "experience_training")
    assert experience["found"]
    assert "Acme Labs" in experience["original_text"]
    assert "Data Analyst Intern" in experience["original_text"]


def test_improvement_does_not_classify_education_or_projects_as_employment() -> None:
    report = analyze_resume_improvements(
        "Education\nBachelor of Science, 2020 - 2024\n"
        "Projects\nPython Developer Portfolio | 2022 - 2023",
        [],
    )
    sections = {section["key"]: section for section in report["sections"]}
    assert sections["education"]["found"]
    assert sections["projects"]["found"]
    assert not sections["experience_training"]["found"]


def test_improvement_does_not_infer_employment_from_unheaded_project_content() -> None:
    report = analyze_resume_improvements(
        "Project: Data Analyst Intern Portfolio\nAcme Labs\nJan 2024 - May 2024",
        [],
    )
    experience = next(section for section in report["sections"] if section["key"] == "experience_training")
    assert not experience["found"]


def test_summary_suggestions_use_resume_supported_details_without_invention() -> None:
    report = analyze_resume_improvements(
        "Professional Summary\nMotivated Python developer.\n"
        "Technical Skills\nPython, FastAPI\n"
        "Projects\n- Built an API with Python and FastAPI.",
        [
            {"name": "Python", "aliases": [], "evidence": ["Built an API with Python and FastAPI."]},
            {"name": "FastAPI", "aliases": [], "evidence": ["Built an API with Python and FastAPI."]},
        ],
    )
    summary = next(section for section in report["sections"] if section["key"] == "professional_summary")
    suggestion = next(item for item in summary["suggestions"] if item["category"] == "vague_wording")
    assert suggestion["original_text"] == "Motivated Python developer."
    assert suggestion["suggested_text"] == "Python developer with documented skills in FastAPI."
    assert "- Built an API with Python and FastAPI." in suggestion["evidence"]
    assert "[" not in suggestion["suggested_text"]
    assert re.findall(r"\d+", suggestion["suggested_text"]) == []


def test_summary_without_supporting_evidence_does_not_add_resume_facts() -> None:
    report = analyze_resume_improvements(
        "Professional Summary\nMotivated developer.",
        [],
    )
    summary = next(section for section in report["sections"] if section["key"] == "professional_summary")
    suggestion = next(item for item in summary["suggestions"] if item["category"] == "vague_wording")
    assert suggestion["suggested_text"] == "developer."
    assert suggestion["evidence"] == []


def test_resume_improvement_api_persists_results(client) -> None:
    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "improvement.pdf",
                valid_pdf_bytes(
                    "Projects\n"
                    "- Worked on a Python API in order to process data\n"
                    "Technical Skills: Python, FastAPI"
                ),
                "application/pdf",
            )
        },
    )
    assert upload.status_code == 201
    resume_id = upload.json()["id"]
    assert client.get(f"/resumes/{resume_id}/improvement").status_code == 404

    generated = client.post(f"/resumes/{resume_id}/improvement")
    assert generated.status_code == 200
    body = generated.json()
    assert body["resume_id"] == resume_id
    assert len(body["sections"]) == 5
    assert body["summary"]["total_suggestions"] > 0

    loaded = client.get(f"/resumes/{resume_id}/improvement")
    assert loaded.status_code == 200
    assert loaded.json()["sections"] == body["sections"]

    refreshed = client.post(f"/resumes/{resume_id}/improvement")
    assert refreshed.status_code == 200
    assert refreshed.json()["summary"] == body["summary"]


def test_resume_improvement_api_handles_missing_and_unreadable_resumes(client) -> None:
    missing = client.post("/resumes/not-a-real-id/improvement")
    assert missing.status_code == 404

    upload = client.post(
        "/resumes/upload",
        files={
            "file": ("scanned.pdf", scanned_pdf_bytes(), "application/pdf"),
        },
    )
    assert upload.status_code == 201
    unreadable = client.post(f"/resumes/{upload.json()['id']}/improvement")
    assert unreadable.status_code == 409
