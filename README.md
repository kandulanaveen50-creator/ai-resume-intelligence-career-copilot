# AI-Powered Resume Intelligence & Career Copilot

An explainable, AI-powered career intelligence platform that helps candidates analyze resumes, match job descriptions, identify skill gaps, discover career opportunities, improve resumes, and prepare for interviews.

**Built with React, TypeScript, Python, FastAPI, NLP, and Machine Learning.**

---

## Overview

Candidates often struggle to understand how well their resumes align with job descriptions, which skills they are missing, and how to prepare for interviews.

The **AI-Powered Resume Intelligence & Career Copilot** addresses these challenges through document processing, rule-based skill extraction, TF-IDF matching, pretrained semantic embeddings, explainable scoring, and evidence-grounded recommendations.

The platform provides a centralized workspace for managing multiple resumes and exploring career opportunities.

## Key Features

### 1. Resume Management
- Upload PDF and DOCX resumes.
- Extract resume text and identify skills.
- Manage multiple independently analyzed resumes.
- View processing status and resume metadata.
- Delete resumes and their associated analysis records.
- Configure per-file and aggregate storage limits.

### 2. Resume Analysis
- Extract and display resume content.
- Identify categorized technical skills.
- Display skill occurrence counts and supporting evidence.
- Inspect persisted extraction results.

### 3. Job Description Matching
- Compare a resume against a job description.
- Identify matching and missing skills.
- Calculate transparent compatibility scores.
- Combine skill coverage, TF-IDF similarity, and semantic similarity.
- Save and revisit previous job matches.

### 4. Skill Gap Analysis
- Identify skills missing from job requirements.
- Distinguish resume-supported skills from missing skills.
- Highlight required and preferred skill gaps.

### 5. Career Recommendations
- Generate explainable career-role recommendations.
- Use resume skills and available evidence.
- Save and retrieve recommendation results.

### 6. Resume Improvement
- Generate resume summary improvement suggestions.
- Identify missing or incomplete project information.
- Provide evidence-based recommendations.
- Avoid inventing skills, achievements, metrics, or experience.

### 7. Interview Preparation
- Generate likely interview questions and sample answers.
- Support technical, HR, resume-based, project-based, and job-description-based interviews.
- Choose beginner, intermediate, or advanced difficulty.
- Generate 10, 15, 20, or 30 requested questions.
- View key points, preparation tips, and evidence labels.
- Search, filter, favorite, copy, and download preparation notes.

### 8. Workspace Settings
- Manage profile and job preferences.
- Select a default resume.
- Configure preferred job roles.
- Switch between light, dark, and system themes.
- Manage local workspace preferences.

---

## Project Status

The main application workflows are implemented and connected to the backend.

The platform supports multiple resumes within a configured workspace, without a fixed resume-count cap. Storage limits are configurable.

Important implementation details:

- Interview preparation uses deterministic, evidence-grounded question generation.
- Resume improvement uses local deterministic rules.
- Job matching uses a skills taxonomy, TF-IDF, and an optional pretrained Sentence Transformer.
- Workspace preferences are stored locally in the browser.
- Authentication and account-based data synchronization are not implemented.
- OCR is not implemented.
- External LLM integration is not enabled.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, TypeScript |
| UI | Tailwind CSS, Recharts, Lucide React |
| API Communication | Axios, React Router |
| Backend | Python, FastAPI, Pydantic |
| Database | SQLAlchemy, SQLite, PostgreSQL |
| NLP / ML | scikit-learn, spaCy, Sentence Transformers |
| Similarity | TF-IDF, Cosine Similarity |
| Document Processing | PyMuPDF, python-docx |
| Testing | Pytest, Vitest |
| Deployment | Docker, Docker Compose |
| CI | GitHub Actions |

## Architecture

The application follows a frontend-backend architecture.

- **Frontend:** Provides the dashboard, resume management, analysis views, and career preparation workflows.
- **Backend:** Exposes REST APIs and handles document processing, analysis, persistence, and recommendations.
- **Database:** Stores resume records, extraction results, job matches, recommendations, improvement analyses, and interview preparation results.
- **NLP/ML Services:** Handle skill extraction, text similarity, and semantic matching.

## Project Structure

```text
resume-intelligence-copilot/
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       ├── services/
│       ├── types/
│       └── utils/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── extraction/
│   │   ├── ml/
│   │   ├── models/
│   │   ├── nlp/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── utils/
│   │
│   ├── migrations/
│   ├── evaluation/
│   └── tests/
│
├── docs/
├── .github/
│   └── workflows/
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.12+
- Node.js 22+
- npm
- Git
- Docker Desktop (optional)

### 1. Clone the repository

```bash
git clone https://github.com/kandulanaveen50-creator/ai-resume-intelligence-career-copilot.git

cd ai-resume-intelligence-career-copilot
```

### 2. Backend Setup

Open a terminal in the project root:

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip

pip install -r requirements.txt
```

Copy the example environment file:

```powershell
copy ..\.env.example .env
```

Apply database migrations:

```powershell
alembic upgrade head
```

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Backend API:

`http://localhost:8000`

Interactive API documentation:

`http://localhost:8000/docs`

### 3. Frontend Setup

Open another terminal:

```powershell
cd frontend

npm ci

npm run dev
```

Frontend:

`http://localhost:5173`

### 4. Environment Configuration

The root `.env.example` provides example backend and database configuration.

The frontend also provides `frontend/.env.example`.

Review the configuration before running the application. Never commit real API keys, credentials, or environment-specific secrets.

## Docker Setup

Docker Desktop is optional.

Copy the example environment file:

```powershell
copy .env.example .env
```

Start the application:

```bash
docker compose up --build
```

Change the example PostgreSQL password before using the stack beyond local development.

## Testing

### Backend Tests

```powershell
cd backend

pytest
```

### Frontend Checks

```powershell
cd frontend

npm run lint

npm run build
```

The repository also includes automated GitHub Actions CI configuration.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| POST | `/resumes/upload` | Upload and process a resume |
| GET | `/resumes` | List resumes with pagination |
| GET | `/resumes/{resume_id}` | Retrieve a resume |
| GET | `/resumes/{resume_id}/extraction` | Retrieve extracted content |
| GET | `/resumes/{resume_id}/skills` | Retrieve skills and evidence |
| GET | `/resumes/{resume_id}/processing` | Retrieve processing status |
| DELETE | `/resumes/{resume_id}` | Delete a resume and its extraction |
| GET | `/dashboard/summary` | Retrieve dashboard summary |
| POST | `/resumes/{resume_id}/matches` | Create a job match |
| GET | `/resumes/{resume_id}/matches` | List saved job matches |
| GET | `/job-matches/{match_id}` | Retrieve a saved match |
| DELETE | `/job-matches/{match_id}` | Delete a saved match |
| POST | `/resumes/{resume_id}/recommendations` | Generate career recommendations |
| GET | `/resumes/{resume_id}/recommendations` | Retrieve recommendations |
| POST | `/resumes/{resume_id}/improvement` | Generate resume improvement analysis |
| GET | `/resumes/{resume_id}/improvement` | Retrieve improvement analysis |
| POST | `/resumes/{resume_id}/interview-preparation` | Generate interview preparation |
| GET | `/resumes/{resume_id}/interview-preparation` | Retrieve saved interview preparation |

See the [API Documentation](docs/API_DOCUMENTATION.md) for additional details.

## Machine Learning and NLP Methodology

The current implementation combines several approaches:

### Skill Extraction
- Text preprocessing and normalization.
- Rule-based skill taxonomy.
- Skill aliases and categorized matching.
- Evidence-based skill identification.

### Job Matching

The compatibility score uses three components:

| Component | Weight |
|---|---:|
| Skill Coverage | 40% |
| TF-IDF Similarity | 30% |
| Semantic Similarity | 30% |

TF-IDF uses cosine similarity to compare resume and job-description text.

Semantic similarity uses the pretrained `all-MiniLM-L6-v2` Sentence Transformer when available.

The application includes documented fallback behavior when semantic model availability is limited.

A compatibility score is an explainable text-matching indicator, not a hiring probability or guarantee of job readiness.

### Resume Improvement

Uses deterministic rules and extracted resume evidence to identify potential improvements. It does not claim LLM-generated analysis.

### Interview Preparation

Uses curated question banks and deterministic selection based on resume skills, projects, job requirements, and selected difficulty.

Resume skill mentions are not treated as proof of practical experience.

No pretrained or custom model is described as a trained application model unless supported by implementation and evaluation evidence.

## Screenshots

Screenshots of the dashboard and main application workflows will be added here.

Suggested screenshots:
- Dashboard
- My Resumes
- Resume Analysis
- Job Matching
- Skill Gap Analysis
- Career Recommendations
- Resume Improvement
- Interview Preparation
- Workspace Settings

## Limitations

- OCR is not configured; scanned PDFs may require OCR.
- Sentence Transformer availability depends on local model download and cache state.
- External LLM providers are not enabled.
- Interview question variety is limited by curated question banks and available resume/job-description evidence.
- Some resume extraction and improvement checks use deterministic heuristics.
- Authentication and account-based user isolation are not implemented.
- Recommendations and compatibility scores should not be interpreted as hiring decisions.

## Future Enhancements

- OCR support for scanned resumes.
- Expanded resume quality and consistency analysis.
- Broader skill-gap insights and evaluation coverage.
- Configurable external LLM integration with explicit user consent.
- Expanded interview question banks.
- More comprehensive model evaluation and comparison.
- Authentication and secure multi-user workspace isolation.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Machine Learning Approach](docs/ML_APPROACH.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [Evaluation Report](docs/EVALUATION_REPORT.md)
- [User Guide](docs/USER_GUIDE.md)

## Privacy and Safety

Resume content is handled within the configured application environment.

External LLM integration is intentionally unconfigured until a future implementation can provide explicit consent and secure data handling.

Users should avoid uploading sensitive documents to publicly accessible deployments.

## Contribution

Contributions are welcome.

Please preserve:

- Explainable analysis.
- Resume privacy.
- Truthful implementation claims.
- Modular architecture.
- Automated tests for new functionality.

## License

A license has not yet been selected. Usage and redistribution terms should be confirmed before publishing under an open-source license.
