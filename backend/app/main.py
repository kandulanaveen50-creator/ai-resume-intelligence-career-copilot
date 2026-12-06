from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.resumes import router as resumes_router
from app.api.job_matches import router as job_matches_router
from app.api.dashboard import router as dashboard_router
from app.api.career_recommendations import router as career_recommendations_router
from app.api.resume_improvement import router as resume_improvement_router
from app.api.interview_preparation import router as interview_preparation_router
from app.core.config import get_settings
import app.models.resume  # Register the Resume SQLAlchemy model.
import app.models.resume_extraction  # Register extraction persistence.
import app.models.job_match  # Register job match persistence.
import app.models.career_recommendation  # Register career recommendation persistence.
import app.models.resume_improvement  # Register resume improvement persistence.
import app.models.interview_preparation  # Register interview preparation persistence.

settings = get_settings()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Backend foundation for resume and career intelligence services.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(resumes_router)
app.include_router(job_matches_router)
app.include_router(dashboard_router)
app.include_router(career_recommendations_router)
app.include_router(resume_improvement_router)
app.include_router(interview_preparation_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
