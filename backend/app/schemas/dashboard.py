from pydantic import BaseModel, Field

from app.schemas.job_match import JobMatchResponse
from app.schemas.resume import ResumeResponse, SkillMatchResponse


class DashboardJobMatchResponse(JobMatchResponse):
    resume_filename: str


class DashboardSummaryResponse(BaseModel):
    total_resumes: int
    processing_counts: dict[str, int] = Field(default_factory=dict)
    latest_resume: ResumeResponse | None = None
    latest_resume_skills: list[SkillMatchResponse] = Field(default_factory=list)
    recent_job_matches: list[DashboardJobMatchResponse] = Field(default_factory=list)
