import pytest

from app.schemas.interview_preparation import InterviewQuestion
from app.services.interview_preparation_service import (
    SKILL_BANK_KEYS,
    TECHNICAL_TOPIC_GROUPS,
    TECHNICAL_TOPIC_LABELS,
    TECHNICAL_QUESTION_BANK,
    generate_interview_preparation,
)
from tests.document_fixtures import valid_pdf_bytes


RESUME_TEXT = (
    "Technical Skills\nPython\n"
    "Projects\n"
    "- Built a Python API to process invoice data for monthly reporting."
)
RESUME_SKILLS = [
    {
        "name": "Python",
        "evidence": ["Built a Python API to process invoice data for monthly reporting."],
    }
]


@pytest.mark.parametrize(
    "category",
    [
        "technical",
        "hr",
        "resume_based",
        "project_based",
        "job_description_based",
        "mixed",
    ],
)
def test_generation_supports_all_categories_and_evidence(category: str) -> None:
    job_description = (
        "Required skills include Python, Docker, and cloud deployment experience."
        if category == "job_description_based"
        else None
    )
    questions = generate_interview_preparation(
        RESUME_TEXT,
        RESUME_SKILLS,
        category,
        "intermediate",
        20 if category == "job_description_based" else 10,
        job_description,
    )

    requested_count = 20 if category == "job_description_based" else 10
    assert len(questions) <= requested_count
    assert all(question["question"] and question["sample_answer"] for question in questions)
    assert all(
        question["simple_answer"]
        and question["important_points"]
        and question["interview_tip"]
        and question["knowledge_basis"]
        for question in questions
    )
    assert len({question["question"].casefold() for question in questions}) == len(questions)
    if category in {"technical", "resume_based", "project_based", "mixed"}:
        assert any(
            "Built a Python API" in snippet
            for question in questions
            for snippet in question["evidence"]
        )
    if category == "job_description_based":
        assert questions
        assert all(
            question["knowledge_basis"] in {"job_requirement", "resume_and_job_evidence"}
            for question in questions
        )


@pytest.mark.parametrize("question_count", [10, 15, 20, 30])
@pytest.mark.parametrize("difficulty", ["beginner", "intermediate", "advanced"])
def test_generation_never_fills_question_count_with_repeats(
    question_count: int,
    difficulty: str,
) -> None:
    questions = generate_interview_preparation(
        RESUME_TEXT,
        RESUME_SKILLS,
        "technical",
        difficulty,
        question_count,
    )

    assert 0 < len(questions) <= question_count
    assert len({question["question"] for question in questions}) == len(questions)


def test_empty_resume_does_not_force_unsupported_project_questions() -> None:
    questions = generate_interview_preparation(
        "",
        [],
        "project_based",
        "beginner",
        10,
    )

    assert questions == []


def test_python_questions_have_real_answers_and_distinct_topics() -> None:
    questions = generate_interview_preparation(
        "Technical Skills\nPython\n",
        [{"name": "Python", "evidence": ["Technical Skills: Python"]}],
        "technical",
        "intermediate",
        10,
    )

    assert 0 < len(questions) <= 10
    assert len({question["question"] for question in questions}) == len(questions)
    assert any("decorator" in question["question"].lower() for question in questions)
    assert all(len(question["sample_answer"]) > 80 for question in questions)
    assert all(question["important_points"] for question in questions)


def test_technical_topics_are_balanced_across_detected_skills() -> None:
    skills = [
        "Python",
        "C++",
        "Java",
        "Machine Learning",
        "SQL",
        "NumPy",
        "Pandas",
        "Data Structures",
    ]
    resume_text = "Technical Skills\n" + "\n".join(skills)
    resume_skills = [{"name": skill} for skill in skills]
    questions = generate_interview_preparation(
        resume_text,
        resume_skills,
        "technical",
        "intermediate",
        10,
    )

    counts: dict[str, int] = {}
    for question in questions:
        counts[question["skill_name"]] = counts.get(question["skill_name"], 0) + 1
    assert len({question["topic_group"] for question in questions}) >= 5
    assert max(counts.values()) <= 2
    assert len({question["question"] for question in questions}) == len(questions)


def test_required_job_topics_are_prioritized_over_preferred_and_resume_only_topics() -> None:
    skills = ["Python", "FastAPI", "SQL", "Pandas"]
    resume_text = "Technical Skills\n" + "\n".join(skills)
    resume_skills = [{"name": skill} for skill in skills]
    job_description = (
        "Required Skills\nPython and FastAPI are required for API development.\n"
        "Preferred Skills\nSQL database query experience is preferred."
    )
    questions = generate_interview_preparation(
        resume_text,
        resume_skills,
        "technical",
        "intermediate",
        10,
        job_description,
    )

    assert [question["job_skill_priority"] for question in questions[:2]] == [
        "required",
        "required",
    ]
    assert any(
        question["skill_name"] == "SQL" and question["job_skill_priority"] == "preferred"
        for question in questions
    )
    assert any(
        question["skill_name"] == "Pandas" and question["job_skill_priority"] is None
        for question in questions
    )


@pytest.mark.parametrize(
    "difficulty",
    ["beginner", "intermediate", "advanced"],
)
def test_sql_question_bank_respects_selected_difficulty(difficulty: str) -> None:
    questions = generate_interview_preparation(
        "Technical Skills\nSQL",
        [{"name": "SQL"}],
        "technical",
        difficulty,
        10,
    )

    assert questions
    assert all(question["difficulty_level"] == difficulty for question in questions)


def test_question_banks_cover_requested_detected_skill_groups() -> None:
    required_skills = {
        "Python", "C", "C++", "Java", "JavaScript", "R",
        "Data Structures", "Algorithms", "Object-Oriented Programming",
        "Operating Systems", "Computer Networks", "Database Management Systems",
        "Machine Learning", "Deep Learning", "Reinforcement Learning",
        "Artificial Intelligence", "Natural Language Processing", "Computer Vision",
        "NumPy", "Pandas", "Matplotlib", "Scikit-learn", "TensorFlow",
        "PyTorch", "OpenCV", "Flask", "FastAPI", "SQL", "HTML", "CSS",
        "Git", "GitHub",
    }

    assert {skill.casefold() for skill in required_skills}.issubset(SKILL_BANK_KEYS)
    assert all(len(TECHNICAL_QUESTION_BANK[key]) >= 3 for key in SKILL_BANK_KEYS.values())
    assert set(SKILL_BANK_KEYS).issubset(TECHNICAL_TOPIC_GROUPS)
    assert set(TECHNICAL_TOPIC_GROUPS.values()).issubset(TECHNICAL_TOPIC_LABELS)
    assert all(
        {"beginner", "intermediate", "advanced"}.issubset(
            {card.difficulty for card in TECHNICAL_QUESTION_BANK[key]}
        )
        for key in SKILL_BANK_KEYS.values()
    )


def test_job_description_uses_only_detected_skill_topics_and_marks_missing_skill() -> None:
    questions = generate_interview_preparation(
        "Education\nBachelor of Science",
        [],
        "job_description_based",
        "intermediate",
        10,
        "Strong SQL query and database skills are required for this role.",
    )

    assert questions
    assert any("GROUP BY" in question["question"] for question in questions)
    assert all(question["knowledge_basis"] == "job_requirement" for question in questions)
    assert all(
        "skill was not detected in the extracted resume skills" in question["sample_answer"]
        for question in questions
    )


def test_hr_questions_are_realistic_and_personalization_is_explicit() -> None:
    questions = generate_interview_preparation(
        "Education\nBachelor of Technology in Artificial Intelligence and Machine Learning",
        [],
        "hr",
        "intermediate",
        10,
    )

    question_text = [question["question"] for question in questions]
    assert "Tell me about yourself." in question_text
    assert "Why did you choose Artificial Intelligence and Machine Learning?" in question_text
    assert "Why should we hire you?" in question_text
    assert all(question["sample_answer"].strip() for question in questions)
    assert any("[your actual reason]" in question["sample_answer"] for question in questions)
    assert all(question["interview_tip"].strip() for question in questions)


def test_project_questions_use_project_title_and_supported_methods_only() -> None:
    text = (
        "Projects\n"
        "UAV Traffic Management\n"
        "- Built a multi-agent system using reinforcement learning for UAV traffic management.\n"
        "Wireless Sensor Network Routing\n"
        "- Studied cluster-head selection and optimal path routing for a wireless sensor network."
    )
    questions = generate_interview_preparation(
        text,
        [],
        "project_based",
        "intermediate",
        30,
    )

    assert any(
        'Why did “UAV Traffic Management” use a multi-agent approach?' == question["question"]
        for question in questions
    )
    assert any(
        'What is cluster-head selection in “Wireless Sensor Network Routing”?' == question["question"]
        for question in questions
    )
    method_questions = [
        question for question in questions
        if "multi-agent" in question["question"].lower()
        or "cluster-head" in question["question"].lower()
        or "reinforcement learning" in question["question"].lower()
    ]
    assert method_questions
    assert all(question["evidence"] for question in method_questions)
    assert len({question["question"] for question in questions}) == len(questions)
    assert not any("accuracy" in question["question"].lower() for question in questions)


def test_project_missing_contribution_and_outcome_use_placeholders() -> None:
    questions = generate_interview_preparation(
        "Projects\nLibrary Management System",
        [],
        "project_based",
        "beginner",
        10,
    )

    contribution = next(question for question in questions if "personally contribute" in question["question"])
    outcome = next(question for question in questions if "verify" in question["question"])
    assert contribution["evidence"] == []
    assert "[Add your actual responsibility" in contribution["sample_answer"]
    assert outcome["evidence"] == []
    assert "[Share a result only if you measured" in outcome["sample_answer"]


def test_mixed_category_generation_has_topic_variety_without_duplicates() -> None:
    text = (
        "Technical Skills\nPython\n"
        "Education\nBachelor of Computer Science\n"
        "Projects\nInvoice API\n- Built a Python API to process invoice data."
    )
    questions = generate_interview_preparation(
        text,
        [{"name": "Python", "evidence": ["Built a Python API to process invoice data."]}],
        "mixed",
        "intermediate",
        10,
    )

    assert len(questions) == 10
    assert len({question["question"] for question in questions}) == 10
    assert len({question["category"] for question in questions}) >= 3


def test_legacy_saved_question_defaults_new_answer_metadata() -> None:
    question = InterviewQuestion.model_validate({
        "category": "technical",
        "question": "What is Python?",
        "sample_answer": "A programming language.",
        "evidence": [],
    })

    assert question.simple_answer == "A programming language."
    assert question.important_points == []
    assert question.knowledge_basis == "legacy_saved_result"


def test_interview_preparation_api_persists_and_refreshes(client) -> None:
    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "interview.pdf",
                valid_pdf_bytes(RESUME_TEXT),
                "application/pdf",
            )
        },
    )
    assert upload.status_code == 201
    resume_id = upload.json()["id"]

    before_generation = client.get(
        f"/resumes/{resume_id}/interview-preparation"
    )
    assert before_generation.status_code == 404

    payload = {
        "category": "project_based",
        "difficulty": "beginner",
        "question_count": 10,
    }
    generated = client.post(
        f"/resumes/{resume_id}/interview-preparation",
        json=payload,
    )
    assert generated.status_code == 200, generated.text
    body = generated.json()
    assert body["resume_id"] == resume_id
    assert 0 < len(body["questions"]) <= 10
    assert any("Built a Python API" in item for question in body["questions"] for item in question["evidence"])

    fetched = client.get(f"/resumes/{resume_id}/interview-preparation")
    assert fetched.status_code == 200
    assert fetched.json()["questions"] == body["questions"]

    refreshed = client.post(
        f"/resumes/{resume_id}/interview-preparation",
        json={**payload, "question_count": 15, "difficulty": "advanced"},
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["question_count"] == 15
    assert len(refreshed.json()["questions"]) <= 15
    assert client.get(f"/resumes/{resume_id}/interview-preparation").json() == refreshed.json()


def test_interview_preparation_api_validates_resume_job_match_and_request(client) -> None:
    missing_resume = client.post(
        "/resumes/not-a-real-id/interview-preparation",
        json={"category": "mixed"},
    )
    assert missing_resume.status_code == 404

    upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "interview.pdf",
                valid_pdf_bytes(RESUME_TEXT),
                "application/pdf",
            )
        },
    )
    resume_id = upload.json()["id"]

    missing_job_description = client.post(
        f"/resumes/{resume_id}/interview-preparation",
        json={"category": "job_description_based"},
    )
    assert missing_job_description.status_code == 422

    invalid_count = client.post(
        f"/resumes/{resume_id}/interview-preparation",
        json={"question_count": 12},
    )
    assert invalid_count.status_code == 422

    other_upload = client.post(
        "/resumes/upload",
        files={
            "file": (
                "other.pdf",
                valid_pdf_bytes("Python developer with API experience."),
                "application/pdf",
            )
        },
    )
    other_resume_id = other_upload.json()["id"]
    match = client.post(
        f"/resumes/{other_resume_id}/matches",
        json={
            "job_title": "Python Developer",
            "job_description": "Python developer needed with API development and database skills.",
        },
    )
    assert match.status_code == 201, match.text

    selected_match = client.post(
        f"/resumes/{other_resume_id}/interview-preparation",
        json={
            "category": "job_description_based",
            "job_match_id": match.json()["id"],
        },
    )
    assert selected_match.status_code == 200, selected_match.text
    assert selected_match.json()["job_match_id"] == match.json()["id"]
    technical_question = selected_match.json()["questions"][0]
    assert technical_question["skill_name"] == "Python"
    assert technical_question["topic_group"]
    assert technical_question["difficulty_level"] == "intermediate"
    assert technical_question["job_skill_priority"] in {"required", "preferred", "unspecified"}

    personalized_hr = client.post(
        f"/resumes/{other_resume_id}/interview-preparation",
        json={"category": "hr", "job_match_id": match.json()["id"]},
    )
    assert personalized_hr.status_code == 200, personalized_hr.text
    role_question = next(
        question for question in personalized_hr.json()["questions"]
        if question["question"] == "Why are you interested in this role?"
    )
    assert "Python Developer" in role_question["sample_answer"]

    wrong_resume_match = client.post(
        f"/resumes/{resume_id}/interview-preparation",
        json={
            "category": "job_description_based",
            "job_match_id": match.json()["id"],
        },
    )
    assert wrong_resume_match.status_code == 404
