from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

InterviewCategory = Literal[
    "technical",
    "hr",
    "resume_based",
    "project_based",
    "job_description_based",
    "mixed",
]
InterviewQuestionCategory = Literal[
    "technical",
    "hr",
    "resume_based",
    "project_based",
    "job_description_based",
]
InterviewDifficulty = Literal["beginner", "intermediate", "advanced"]
InterviewQuestionCount = Literal[10, 15, 20, 30]
InterviewJobSkillPriority = Literal["required", "preferred", "unspecified"]
InterviewKnowledgeBasis = Literal[
    "general_technical_knowledge",
    "resume_evidence",
    "job_requirement",
    "resume_and_job_evidence",
    "personalization_prompt",
    "legacy_saved_result",
]


class InterviewPreparationCreate(BaseModel):
    category: InterviewCategory = "mixed"
    difficulty: InterviewDifficulty = "intermediate"
    question_count: InterviewQuestionCount = 10
    job_match_id: str | None = None
    job_description: str | None = Field(default=None, max_length=20000)

    @field_validator("job_match_id")
    @classmethod
    def clean_job_match_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("job_description")
    @classmethod
    def clean_job_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) < 20:
            raise ValueError("Job description is too short. Provide at least 20 characters.")
        return cleaned

    @model_validator(mode="after")
    def validate_job_description_source(self) -> "InterviewPreparationCreate":
        if self.job_match_id and self.job_description:
            raise ValueError("Choose a saved job match or enter a job description, not both.")
        if (
            self.category == "job_description_based"
            and not self.job_match_id
            and not self.job_description
        ):
            raise ValueError(
                "A saved job match or a job description is required for this category."
            )
        return self


class InterviewQuestion(BaseModel):
    category: InterviewQuestionCategory
    question: str
    sample_answer: str
    simple_answer: str
    skill_name: str | None = None
    topic_group: str | None = None
    difficulty_level: InterviewDifficulty | None = None
    job_skill_priority: InterviewJobSkillPriority | None = None
    important_points: list[str] = Field(default_factory=list)
    interview_tip: str = (
        "Personalize this answer with accurate details from your own experience."
    )
    knowledge_basis: InterviewKnowledgeBasis = "legacy_saved_result"
    evidence: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def preserve_legacy_sample_answers(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        data = dict(value)
        answer = data.get("simple_answer") or data.get("sample_answer")
        if answer:
            data.setdefault("simple_answer", answer)
            data.setdefault("sample_answer", answer)
        return data


class InterviewPreparationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resume_id: str
    job_match_id: str | None
    category: InterviewCategory
    difficulty: InterviewDifficulty
    question_count: InterviewQuestionCount
    questions: list[InterviewQuestion]
    disclaimer: str
    generated_at: datetime
