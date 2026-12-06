# Backend

FastAPI foundation with SQLAlchemy, Pydantic, SQLite/PostgreSQL support, and a modular package layout.

## Setup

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

- API documentation: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

## Tests

```powershell
pytest
```

## Architecture

The backend is organized as FastAPI routes, Pydantic schemas, SQLAlchemy models, application services, document-processing utilities, NLP modules, ML modules, database setup, and shared utilities.

## Environment Variables

Copy the root `.env.example` to `.env`. Relevant keys include `APP_ENV`, `DATABASE_URL`, `MAX_UPLOAD_SIZE_MB`, `MAX_STORAGE_SIZE_MB`, `ALLOWED_UPLOAD_EXTENSIONS`, `LLM_PROVIDER`, `LLM_API_KEY`, and `CORS_ORIGINS`.

Resume uploads have no configured count limit. `MAX_UPLOAD_SIZE_MB` limits an individual file; `MAX_STORAGE_SIZE_MB` limits the combined size of resumes recorded in the configured workspace database (default: 1024 MB). Both are configurable in `.env`. In this application, a workspace means the configured backend database and upload directory; user-account isolation is not provided.

Do not commit API keys or production credentials.

## Database

SQLite is the local fallback. PostgreSQL is the production target. Apply Alembic migrations before starting the API:

```powershell
alembic upgrade head
```

## API Documentation

FastAPI generates Swagger UI and ReDoc from the application. These routes are available only while Uvicorn is running.

## ML and NLP

Phase 4 adds TF-IDF and reusable Sentence Transformer matching. Set
`SEMANTIC_MODEL_NAME=all-MiniLM-L6-v2` and `SEMANTIC_MODEL_ENABLED=true`
for the default lightweight model. The model may download on first use and is
not downloaded by ordinary unit tests.

## Phase 2: Resume Upload API

The implemented backend now provides:

- SQLAlchemy database setup for SQLite or PostgreSQL
- Alembic migration support
- A private `Resume` table
- PDF and DOCX upload validation
- Magic-header or ZIP-structure validation
- Upload size and extension limits
- Resume listing, retrieval, and secure deletion endpoints
- Independent extraction and analysis records linked to each resume
- Configurable per-file and aggregate workspace storage limits

Uploaded files are stored with generated names under `UPLOAD_DIR`; the API does not expose public file URLs.

## Phase 2 API

| Method | Path | Description |
|---|---|---|
| POST | `/resumes/upload` | Upload and validate a PDF or DOCX |
| GET | `/resumes` | List resumes with limit and offset |
| GET | `/resumes/{resume_id}` | Get one resume record |
| DELETE | `/resumes/{resume_id}` | Delete the file and database record |

## Database Migrations

```powershell
alembic upgrade head
alembic downgrade base
```

## Phase 2 Tests

```powershell
pytest tests/test_health.py tests/test_resumes.py
```

## Phase 3: Extraction and Skills

Resume uploads are extracted synchronously. Extraction results, normalized text, processing status, metadata, and explainable skill matches are persisted per resume. OCR is not configured; image-only or low-text PDFs are marked as requiring OCR.

| Method | Path | Description |
|---|---|---|
| GET | `/resumes/{resume_id}/extraction` | Get extracted and normalized text, metadata, skills, and errors |
| GET | `/resumes/{resume_id}/skills` | Get taxonomy matches with occurrences and evidence |
| GET | `/resumes/{resume_id}/processing` | Get processing status and metadata |

The extraction result is stored one-to-one with its resume and removed when
the resume is deleted. Run `alembic upgrade head` before starting the API.

## Phase 5 dashboard summary

`GET /dashboard/summary` reads live resume counts, processing state, skills on
the latest resume, and up to five recent persisted job matches. No activity
feed is returned because activity events are not stored by the backend.
