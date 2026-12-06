from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class JobMatchCreate(BaseModel):
    job_description: str = Field(min_length=20, max_length=20000)
    job_title: str | None = Field(default=None, max_length=255)
    company: str | None = Field(default=None, max_length=255)

    @field_validator("job_description")
    @classmethod
    def reject_blank_description(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Job description cannot be empty.")
        if len(cleaned) < 20:
            raise ValueError("Job description is too short. Provide at least 20 characters.")
        return cleaned

    @field_validator("job_title", "company")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class JobMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    resume_id: str
    job_title: str | None
    company: str | None
    job_description: str
    extracted_job_skills: list[dict[str, Any]]
    matched_skills: list[dict[str, Any]]
    missing_required_skills: list[dict[str, Any]]
    missing_preferred_skills: list[dict[str, Any]]
    missing_unspecified_skills: list[dict[str, Any]]
    partially_matched_skills: list[dict[str, Any]]
    keyword_matches: list[str]
    missing_keywords: list[str]
    tfidf_score: float
    semantic_score: float | None
    skill_coverage_score: float
    final_compatibility_score: float
    scoring_weights: dict[str, Any]
    score_explanation: dict[str, Any]
    recommendations: list[str]
    model_name: str | None
    matching_method: str
    semantic_status: Literal["available", "unavailable", "disabled", "insufficient_text"]
    semantic_error: str | None
    created_at: datetime
