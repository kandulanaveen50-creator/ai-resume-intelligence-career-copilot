from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, field_validator


class ResumeImprovementSuggestion(BaseModel):
    category: Literal[
        "vague_wording",
        "clarity",
        "grammar",
        "structure",
        "missing_technical_detail",
        "measurable_impact",
        "repeated_wording",
        "section_presence",
    ]
    severity: Literal["info", "low", "medium"]
    original_text: str
    suggested_text: str
    explanation: str
    evidence: list[str]

    @field_validator("evidence", mode="before")
    @classmethod
    def remove_invalid_evidence(cls, value: Any) -> list[str]:
        if not isinstance(value, (list, tuple)):
            return []
        cleaned: list[str] = []
        for item in value:
            if not isinstance(item, str):
                continue
            snippet = item.strip()
            if (
                not snippet
                or not any(character.isalnum() for character in snippet)
                or snippet.casefold() in {"null", "none", "undefined"}
                or all(character in "-*•▪· " for character in snippet)
            ):
                continue
            cleaned.append(snippet)
        return list(dict.fromkeys(cleaned))


class ResumeImprovementSection(BaseModel):
    key: str
    title: str
    found: bool
    original_text: str
    detected_skills: list[str]
    suggestions: list[ResumeImprovementSuggestion]


class ResumeImprovementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resume_id: str
    summary: dict[str, Any]
    sections: list[ResumeImprovementSection]
    disclaimer: str
    generated_at: datetime
