from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

ProcessingStatus = Literal["pending", "processing", "completed", "failed"]


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    file_type: str
    mime_type: str
    size_bytes: int
    status: str
    processing_status: ProcessingStatus
    processing_error: str | None
    created_at: datetime
    updated_at: datetime


class SkillMatchResponse(BaseModel):
    name: str
    category: str
    aliases: list[str] = Field(default_factory=list)
    occurrences: int
    evidence: list[str]

    @field_validator("evidence", mode="before")
    @classmethod
    def remove_blank_evidence(cls, value: Any) -> Any:
        if isinstance(value, list):
            return [
                snippet.strip()
                for snippet in value
                if isinstance(snippet, str) and snippet.strip()
            ]
        return value


class ResumeExtractionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resume_id: str
    processing_status: ProcessingStatus
    extracted_text: str | None
    normalized_text: str | None
    page_count: int | None
    extraction_metadata: dict[str, Any]
    skills: list[SkillMatchResponse]
    error_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def total_skills(self) -> int:
        return len(self.skills)


class ResumeSkillsResponse(BaseModel):
    resume_id: str
    processing_status: ProcessingStatus
    skills: list[SkillMatchResponse]
    total_skills: int
    error_code: str | None
    error_message: str | None


class ResumeProcessingStatusResponse(BaseModel):
    resume_id: str
    processing_status: ProcessingStatus
    error_code: str | None = None
    error_message: str | None = None
    page_count: int | None = None
    extraction_metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None
