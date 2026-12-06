import re
from typing import Iterable

from app.ml.semantic_matcher import calculate_semantic_match
from app.ml.tfidf_matcher import calculate_tfidf_match
from app.nlp.skills import extract_skills


def _priority(text: str, skill_name: str) -> str:
    pattern = re.compile(re.escape(skill_name), re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        return "unspecified"
    position = match.start()
    segment = text[max(0, position - 250):position]
    markers = [
        (segment.lower().rfind(marker), marker)
        for marker in ("preferred", "nice to have", "bonus", "optional", "desirable",
                       "required", "must have", "mandatory", "essential", "minimum")
    ]
    marker_positions = [(position, marker) for position, marker in markers if position >= 0]
    if marker_positions:
        _, nearest_marker = max(marker_positions, key=lambda item: item[0])
        if nearest_marker in {"preferred", "nice to have", "bonus", "optional", "desirable"}:
            return "preferred"
        return "required"
    return "unspecified"


def extract_job_skills(job_text: str) -> list[dict[str, object]]:
    skills = []
    for match in extract_skills(job_text):
        skills.append({
            "name": match.name,
            "category": match.category,
            "aliases": match.aliases,
            "priority": _priority(job_text, match.name),
            "occurrences": match.occurrences,
            "evidence": match.evidence,
        })
    return skills


def calculate_skill_match(
    resume_skills: Iterable[dict[str, object]],
    job_skills: Iterable[dict[str, object]],
) -> dict[str, list[dict[str, object]] | float]:
    resume_by_name = {
        str(skill["name"]).casefold(): skill
        for skill in resume_skills
    }
    matched: list[dict[str, object]] = []
    missing_required: list[dict[str, object]] = []
    missing_preferred: list[dict[str, object]] = []
    missing_unspecified: list[dict[str, object]] = []
    partial: list[dict[str, object]] = []

    for job_skill in job_skills:
        name = str(job_skill["name"])
        resume_skill = resume_by_name.get(name.casefold())
        if resume_skill is not None:
            matched.append({
                "name": name,
                "category": job_skill["category"],
                "priority": job_skill["priority"],
                "resume_evidence": resume_skill.get("evidence", []),
                "job_evidence": job_skill["evidence"],
            })
            continue

        priority = str(job_skill["priority"])
        target = (
            missing_required if priority == "required"
            else missing_preferred if priority == "preferred"
            else missing_unspecified
        )
        target.append({
            "name": name,
            "category": job_skill["category"],
            "priority": priority,
            "evidence": job_skill["evidence"],
        })

    relevant = [skill for skill in job_skills if str(skill["priority"]) != "preferred"]
    matched_names = {str(skill["name"]).casefold() for skill in matched}
    covered_relevant = sum(
        1 for skill in relevant
        if str(skill["name"]).casefold() in matched_names
    )
    coverage = round((covered_relevant / len(relevant)) * 100.0, 2) if relevant else 100.0
    return {
        "matched": matched,
        "missing_required": missing_required,
        "missing_preferred": missing_preferred,
        "missing_unspecified": missing_unspecified,
        "partially_matched": partial,
        "coverage": coverage,
    }


def calculate_compatibility(
    skill_coverage: float,
    tfidf_score: float,
    semantic_score: float | None,
) -> dict[str, object]:
    skill_coverage = max(0.0, min(100.0, float(skill_coverage)))
    tfidf_score = max(0.0, min(100.0, float(tfidf_score)))
    if semantic_score is not None:
        semantic_score = max(0.0, min(100.0, float(semantic_score)))
    original_weights = {"skill": 40.0, "tfidf": 30.0, "semantic": 30.0}
    if semantic_score is None:
        available = original_weights["skill"] + original_weights["tfidf"]
        weights = {
            "skill": round(original_weights["skill"] / available * 100.0, 2),
            "tfidf": round(original_weights["tfidf"] / available * 100.0, 2),
            "semantic": 0.0,
        }
        final_score = (
            skill_coverage * weights["skill"] / 100.0
            + tfidf_score * weights["tfidf"] / 100.0
        )
        fallback = (
            "Semantic matching unavailable. The original project weights were "
            "40% skill, 30% TF-IDF, and 30% semantic. These weights were transparently "
            "renormalized to 57.14% skill and 42.86% TF-IDF for this result."
        )
    else:
        weights = original_weights
        final_score = (
            skill_coverage * 0.40
            + tfidf_score * 0.30
            + semantic_score * 0.30
        )
        fallback = None

    final_score = round(max(0.0, min(100.0, final_score)), 2)
    return {
        "weights": weights,
        "project_weights": original_weights,
        "fallback_explanation": fallback,
        "contributions": {
            "skill": round(skill_coverage * weights["skill"] / 100.0, 2),
            "tfidf": round(tfidf_score * weights["tfidf"] / 100.0, 2),
            "semantic": round(
                semantic_score * weights["semantic"] / 100.0, 2
            ) if semantic_score is not None else 0.0,
        },
        "final_score": final_score,
    }


def build_recommendations(
    skill_match: dict[str, list[dict[str, object]] | float],
) -> list[str]:
    recommendations: list[str] = []
    matched = skill_match["matched"]
    missing_required = skill_match["missing_required"]
    missing_unspecified = skill_match["missing_unspecified"]
    missing_preferred = skill_match["missing_preferred"]
    if matched:
        recommendations.append(
            "Improve an existing project description to make genuinely demonstrated matched skills easier to verify."
        )
    if missing_required:
        names = ", ".join(str(skill["name"]) for skill in missing_required[:5])
        recommendations.append(
            f"For genuinely relevant career goals, add or learn missing required skills: {names}."
        )
    if missing_unspecified:
        names = ", ".join(str(skill["name"]) for skill in missing_unspecified[:5])
        recommendations.append(
            f"Review these job-description skills and only claim or pursue them if they are genuinely relevant: {names}."
        )
    if missing_preferred:
        names = ", ".join(str(skill["name"]) for skill in missing_preferred[:5])
        recommendations.append(
            f"Consider preferred skills that align with your goals: {names}."
        )
    if not recommendations:
        recommendations.append(
            "Tailor the resume summary to concise evidence from projects and experience; do not add claims you cannot support."
        )
    return recommendations
