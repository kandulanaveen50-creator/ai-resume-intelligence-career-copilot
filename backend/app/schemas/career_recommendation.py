from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class LearningRoadmapItem(BaseModel):
    skill: str
    priority: Literal["High", "Medium"]
    why_it_matters: str
    learning_order: int
    project_idea: str


class CareerRoleRecommendation(BaseModel):
    role_title: str
    compatibility_score: float
    matching_skills: list[str]
    missing_skills: list[str]
    important_missing_skills: list[str]
    relevant_projects: list[str]
    reasons: list[str]
    skills_to_improve: list[str]
    learning_roadmap: list[LearningRoadmapItem]
    evidence: list[str]
    score_explanation: dict[str, Any]


class CareerRecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resume_id: str
    recommendations: list[CareerRoleRecommendation]
    generated_at: datetime
