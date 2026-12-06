# AI-Powered Resume Intelligence & Career Copilot

A portfolio-level career intelligence platform for resume analysis, job matching, skill-gap discovery, career recommendations, resume improvement, and interview preparation.

## Problem Statement

Candidates often need explainable, structured feedback across resumes and job requirements. This project will combine document processing, rule-based and pretrained NLP, semantic matching, and transparent scoring.

## Project Status

The responsive dashboard includes resume upload and extraction, job matching,
persisted career recommendations, and evidence-based resume improvement.
It supports multiple independently analyzed resumes in the configured
workspace, with configurable per-file and aggregate storage limits and no
resume-count cap.
Interview preparation is connected to deterministic, evidence-grounded
question generation. Workspace Settings stores profile and job preferences
locally in the browser, applies a persistent theme, and uses the existing
resume APIs for default selection and deletion. It does not sync account data
because this project has no authentication or profile backend. My Resumes is
for file management and compact processing summaries; Resume Analysis is the
dedicated view for extracted text, categorized skills, counts, and evidence.
Matching uses taxonomy skills, TF-IDF, and an optional pretrained Sentence
Transformer. Resume improvement uses local deterministic rules and does not
claim external LLM assistance. OCR is not implemented.

## Technology Stack

- Frontend: React, Vite, TypeScript, Tailwind CSS, Recharts, Lucide React, Axios, React Router
- Backend: Python, FastAPI, Pydantic, SQLAlchemy, Uvicorn
- NLP/ML: scikit-learn, spaCy, Sentence Transformers, TF-IDF
- Documents: PyMuPDF, python-docx
- Database: SQLite local fallback, PostgreSQL production
- Deployment: Docker, Docker Compose, GitHub Actions

## Architecture

```mermaid
flowchart LR
    Browser[React Frontend] --> API[FastAPI Backend]
    API --> Documents[Document Processing]
    API --> NLP[NLP Processing]
    API --> ML[ML Engine]
    API --> Data[(SQLite / PostgreSQL)]
```

## Folder Structure

```text
resume-intelligence-copilot/
├── frontend/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── ml/
│   │   ├── nlp/
│   │   ├── database/
│   │   └── utils/
│   └── tests/
├── docs/
├── .github/workflows/
├── docker-compose.yml
├── Dockerfile
├── .env.example
└── .gitignore
```

## Installation

### Prerequisites

- Node.js 22+
- Python 3.12+
- Docker Desktop (optional)

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy ..\.env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. Backend health: `http://localhost:8000/health`.

## Docker

```powershell
copy .env.example .env
docker compose up --build
```

Change the example PostgreSQL password before using the stack beyond local development.

## Testing

```powershell
cd backend
pytest

cd ..\frontend
npm run lint
npm run build
```

## API Endpoints

Implemented endpoints:

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Backend availability check |
| POST | `/resumes/upload` | Upload a PDF/DOCX and synchronously extract text and skills |
| GET | `/resumes` | List resumes with pagination and processing status |
| GET | `/resumes/{resume_id}` | Retrieve one resume record |
| GET | `/resumes/{resume_id}/extraction` | Retrieve extracted text, metadata, skills, and errors |
| GET | `/resumes/{resume_id}/skills` | Retrieve explainable skill matches and evidence |
| GET | `/resumes/{resume_id}/processing` | Retrieve processing status |
| DELETE | `/resumes/{resume_id}` | Delete a resume file, record, and extraction result |
| GET | `/dashboard/summary` | Retrieve persisted resume counts, latest resume skills, and recent saved matches |
| POST | `/resumes/{resume_id}/matches` | Analyze and persist a job description match |
| GET | `/resumes/{resume_id}/matches` | List saved matches for one resume |
| GET | `/job-matches/{match_id}` | Retrieve one saved job match |
| DELETE | `/job-matches/{match_id}` | Delete one saved job match |
| POST | `/resumes/{resume_id}/recommendations` | Generate and persist explainable career recommendations |
| GET | `/resumes/{resume_id}/recommendations` | Retrieve persisted career recommendations |
| POST | `/resumes/{resume_id}/improvement` | Analyze extracted resume text and persist improvement suggestions |
| GET | `/resumes/{resume_id}/improvement` | Retrieve the persisted resume improvement analysis |
| POST | `/resumes/{resume_id}/interview-preparation` | Generate and persist resume-based interview questions and sample answers |
| GET | `/resumes/{resume_id}/interview-preparation` | Retrieve the latest saved interview preparation |

Interview Preparation supports technical, HR, resume-based, project-based,
job-description-based, and mixed categories; beginner/intermediate/advanced
difficulty; and 10, 15, 20, or 30 requested questions. A saved job match or
manual job description is optional except for job-description-based
interviews. Deterministic, skill-mapped technical question banks and
resume/project/HR prompts include sample answers, key points, tips, and
evidence labels. Technical questions are balanced across detected topics,
prioritize required job skills, and use the selected difficulty's curated bank.
Resume skill mentions are not treated as proof of practical experience.
Questions are deduplicated; fewer than requested may be returned when there is
insufficient distinct evidence. The UI supports topic/search/category/favorite
filters, answer expand/collapse, copying, and text download. No LLM or
fabricated candidate facts are used. The latest result is saved per resume and
reloads after refresh.

Settings profile and job preferences use browser local storage. The selected
default resume preselects resume-scoped tools, and preferred roles are offered
as job-title suggestions in Job Matching. Appearance supports light, dark,
and system themes. My Resumes displays file metadata and a compact summary;
open Resume Analysis and explicitly choose Analyze Resume to inspect the
persisted extraction and taxonomy evidence.

Resume Improvement recognizes common experience, internship, and training
headings, and cautiously detects unheaded entries only when role, date, and
organization-format evidence agree. It filters invalid evidence before
displaying it and uses resume-supported skills to make short or vague summaries
more specific. Project feedback separates exact text and taxonomy-detected
skills from fields not identified in the project text: problem, contribution,
methods/implementation, and outcomes. Results are not independently verified.
Suggestions preserve the source text and do not add facts, skills, metrics, or
achievements; unavailable facts remain explicit prompts.

## Machine Learning Methodology

The current extraction and skill matching implementation uses text
preprocessing and a configurable, rule-based skills taxonomy. Phase 4 adds
TF-IDF/cosine similarity and a lazy `all-MiniLM-L6-v2` Sentence Transformer
service with documented 40/30/30 compatibility weights and transparent fallback
behavior.

No pretrained or custom model is presented as a trained application model unless the implemented code and evaluation evidence support that claim.

## Screenshots

Screenshots will be added after the dashboard and primary workflows are implemented.

## Limitations

- OCR is not configured; scanned/image-based PDFs report that OCR is required.
- Sentence Transformer availability depends on local model download/cache state.
- External LLM providers are not enabled.
- Interview question variety is bounded by deterministic templates and the
  specificity of extracted resume/job-description evidence.
- Scored recommendations should not be interpreted as hiring decisions.

## Future Enhancements

- Expanded resume quality and consistency analysis
- Broader skill-gap insights and evaluation coverage
- Configurable external LLM integration with explicit consent
- OCR support
- Expanded evaluation datasets and model comparison

## Contribution

Contributions should preserve explainability, privacy, and truthful implementation status. Keep changes modular and add focused tests for behavior.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API](docs/API_DOCUMENTATION.md)
- [ML approach](docs/ML_APPROACH.md)
- [Database schema](docs/DATABASE_SCHEMA.md)
- [User guide](docs/USER_GUIDE.md)

## Privacy and Safety

Resume content must remain private and user-controlled. External LLM integration is intentionally unconfigured until a future phase can provide explicit consent and secure handling.

## License

A license has not yet been selected. Use and redistribution terms should be confirmed before publishing the repository.
