import re
from typing import Iterable

from app.nlp.career_roles import CAREER_ROLES, CareerRoleDefinition


ROADMAP_PROJECTS = {
    "Python": "Build and test a small command-line data-processing application.",
    "SQL": "Create a relational database and write queries for realistic reporting questions.",
    "PostgreSQL": "Deploy a small application backed by PostgreSQL and document its schema.",
    "Git": "Publish a small project with a clear README and meaningful commit history.",
    "Machine Learning": "Train, evaluate, and document a baseline model on a public or synthetic dataset.",
    "Scikit-learn": "Compare two scikit-learn models using a reproducible evaluation notebook.",
    "Deep Learning": "Build a baseline neural network and explain training and evaluation results.",
    "TensorFlow": "Create a TensorFlow image or tabular project with saved evaluation metrics.",
    "PyTorch": "Implement a small PyTorch training loop and evaluate an unseen test set.",
    "Natural Language Processing": "Build a text classification project using verified resume text or public data.",
    "Computer Vision": "Build an image classification or object-detection demo using documented test data.",
    "OpenCV": "Process and annotate a small image dataset with documented transformations.",
    "FastAPI": "Create a tested REST API that reads and writes sample data.",
    "Docker": "Containerize an application and document local run instructions.",
    "Pandas": "Clean and analyze a public or synthetic dataset with Pandas.",
    "NumPy": "Implement numerical transformations and validate them with representative data.",
    "Data Structures": "Implement and compare core data structures in a small coding exercise.",
    "Algorithms": "Solve a small set of documented algorithm problems and explain complexity.",
}


def _skill_names(skills: Iterable[dict[str, object]]) -> dict[str, dict[str, object]]:
    return {str(skill["name"]).casefold(): skill for skill in skills}


def extract_relevant_projects(resume_text: str, project_keywords: tuple[str, ...]) -> list[str]:
    lines = resume_text.splitlines()
    projects: list[str] = []
    in_project_section = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if re.search(r"^\s*(?:[-*•]?\s*)projects?\b\s*:?\s*$", stripped, re.IGNORECASE):
            in_project_section = True
            continue
        if in_project_section and re.match(
            r"^\s*(?:[-*•]?\s*)?(?:experience|education|skills|certifications|summary|work\s+experience)\b",
            stripped,
            re.IGNORECASE,
        ):
            break
        if in_project_section:
            if any(keyword in stripped.casefold() for keyword in project_keywords):
                projects.append(stripped[:240])
        elif re.search(r"\bproject\b", stripped, re.IGNORECASE) and any(
            keyword in stripped.casefold() for keyword in project_keywords
        ):
            projects.append(stripped[:240])
    return list(dict.fromkeys(projects))[:5]


def _roadmap(skill_name: str, role_title: str, order: int) -> dict[str, object]:
    priority = "High" if order <= 2 else "Medium"
    return {
        "skill": skill_name,
        "priority": priority,
        "why_it_matters": f"Adds a practical skill commonly used when pursuing the {role_title} role.",
        "learning_order": order,
        "project_idea": ROADMAP_PROJECTS.get(
            skill_name,
            f"Build a small project that demonstrates {skill_name} in a relevant, documented use case.",
        ),
    }


def recommend_for_resume(
    resume_text: str,
    resume_skills: Iterable[dict[str, object]],
    limit: int = 5,
) -> list[dict[str, object]]:
    resume_text = resume_text.strip()
    skill_by_name = _skill_names(resume_skills)
    recommendations: list[dict[str, object]] = []

    for role in CAREER_ROLES:
        role_skills = tuple(dict.fromkeys((*role.required_skills, *role.preferred_skills)))
        matching = [skill for skill in role_skills if skill.casefold() in skill_by_name]
        missing = [skill for skill in role_skills if skill.casefold() not in skill_by_name]
        important_missing = [
            skill for skill in role.required_skills
            if skill.casefold() not in skill_by_name
        ]

        skill_score = (
            sum(100.0 if skill in role.required_skills else 70.0 for skill in matching)
            / sum(100.0 if skill in role.required_skills else 70.0 for skill in role_skills)
            * 100.0
            if role_skills
            else 0.0
        )

        projects = extract_relevant_projects(resume_text, role.project_keywords)
        project_score = min(100.0, len(projects) / 3.0 * 100.0)

        text_folded = resume_text.casefold()
        keyword_hits = sum(
            1 for keyword in role.project_keywords if keyword.casefold() in text_folded
        )
        keyword_score = (
            keyword_hits / len(role.project_keywords) * 100.0
            if role.project_keywords
            else 0.0
        )

        compatibility = round(
            min(100.0, max(0.0, skill_score * 0.50 + project_score * 0.25 + keyword_score * 0.25)),
            2,
        )
        if not matching:
            continue

        evidence: list[str] = []
        for skill in matching[:5]:
            resume_skill = skill_by_name[skill.casefold()]
            evidence.extend(str(item) for item in resume_skill.get("evidence", []) if item)

        reasons: list[str] = []
        if matching:
            reasons.append(
                f"Resume evidence demonstrates {', '.join(matching[:5])}."
            )
        if projects:
            reasons.append(
                f"{len(projects)} relevant project evidence {('item' if len(projects) == 1 else 'items')} found."
            )
        if important_missing:
            reasons.append(
                f"Important role skills not detected: {', '.join(important_missing[:5])}."
            )

        roadmap = [
            _roadmap(skill, role.title, index)
            for index, skill in enumerate(missing[:5], start=1)
        ]

        recommendations.append({
            "role_title": role.title,
            "compatibility_score": compatibility,
            "matching_skills": matching,
            "missing_skills": missing,
            "important_missing_skills": important_missing,
            "relevant_projects": projects,
            "reasons": reasons,
            "skills_to_improve": missing[:5],
            "learning_roadmap": roadmap,
            "evidence": list(dict.fromkeys(evidence))[:10],
            "score_explanation": {
                "weights": {
                    "matched_skills": 50,
                    "project_relevance": 25,
                    "resume_keywords": 25,
                },
                "components": {
                    "skill_score": round(skill_score, 2),
                    "project_score": round(project_score, 2),
                    "keyword_score": round(keyword_score, 2),
                },
                "formula": "0.50 * skill score + 0.25 * project relevance + 0.25 * resume keyword relevance",
                "disclaimer": "An explainable compatibility aid, not a hiring probability or guarantee of readiness.",
            },
        })

    recommendations.sort(
        key=lambda item: (
            -float(item["compatibility_score"]),
            str(item["role_title"]).casefold(),
        )
    )
    return recommendations[:limit]
