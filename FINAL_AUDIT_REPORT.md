# Final Audit Report

## 1. Executive Summary

The application was audited across backend, frontend, database, ML/NLP, security, dependencies, setup, and documentation. The core backend and frontend test suites are passing after the audit fixes.

Final project status: **FIXED**

Important verification caveat: a browser automation session was not used, so the complete UI workflow is **NOT VERIFIED** manually. The API workflow was verified against an isolated temporary database.

## 2. Repository Structure Reviewed

Reviewed project-level configuration, Docker files, backend source and tests, migrations, frontend source and tests, ML/NLP code, evaluation assets, and project documentation.

Audit checklist:

- Backend routes, schemas, services, models, migrations, extraction, and storage
- Frontend navigation, API integration, states, tests, build, and lint
- TF-IDF, skill matching, semantic matching, compatibility formulas, and evaluation
- SQLite/PostgreSQL configuration and isolated database behavior
- Upload validation, file handling, CORS, and secret handling
- Dependency manifests and lock files
- Setup, Docker, API connectivity, persistence, and deletion

## 3. Issues Identified

- `safe_filename()` relied only on the host platform's path separator, so a Windows-style traversal name might not be sanitized consistently in a different runtime.
- DOCX archive validation did not limit decompressed archive size or individual entry size.
- Job-description priority detection was limited to a single line and could miss paragraph-level preferred/required markers.
- Compatibility calculations did not clamp externally supplied component values.
- The `created_at` index existed in the Alembic migration but was not declared on the SQLAlchemy `JobMatch.created_at` column.
- The frontend setup documentation used `npm install` even though a committed `package-lock.json` supports reproducible `npm ci` installation.

## 4. Issues Fixed

### FIXED

- Added cross-platform filename separator normalization and NUL rejection in `backend/app/utils/file_validation.py`.
- Added DOCX decompressed-size and entry-size limits in `backend/app/utils/file_validation.py`.
- Expanded job-skill priority detection to a bounded text window around each detected skill in `backend/app/services/job_matching_service.py`.
- Added 0-100 clamping for compatibility inputs in `backend/app/services/job_matching_service.py`.
- Added `index=True` to `JobMatch.created_at` in `backend/app/models/job_match.py`.
- Added focused tests for traversal-style filenames, paragraph-level priority detection, and compatibility clamping.
- Updated frontend setup documentation to use `npm ci`.
- Added shared job-match metadata display formatting and tests for title/company combinations.
- Implemented the rule-based Career Recommendations engine, persistence, API, and frontend page.
- Completed persisted career recommendation retrieval, retry states, resume selection, and stale-state cleanup on resume deletion.

## 5. Backend Audit Results

**VERIFIED**

- FastAPI routes and health endpoint
- Pydantic request validation
- PDF and DOCX validation and extraction
- Skill extraction and evidence
- Saved job-match API
- Resume listing, retrieval, and deletion
- SQLAlchemy session usage
- One-time extraction persistence
- Resume cascade relationships
- HTTP status behavior

All 45 backend tests passed after the fixes.

One Starlette test-client deprecation warning remains for `anyio.abc.BlockingPortal`; it does not affect test behavior.

## 6. Frontend Audit Results

**VERIFIED**

- TypeScript compilation
- Vite production build
- Vitest suite
- Oxlint
- Upload, loading, empty, error, resume deletion, extraction, job matching, and coming-soon states

Career Recommendations and Resume Improvement are connected to real backend
services. Interview Preparation and settings remain explicitly marked Coming
Soon and do not display fabricated results.

Browser automation/manual visual verification was not performed.

## 7. Database Audit Results

**VERIFIED**

- Alembic migrations were applied successfully to an isolated SQLite database.
- Resume extraction and job-match foreign keys use cascade deletion.
- Resume delete removes the persisted database record and uploaded file.
- Temporary API verification confirmed a resume persists after upload and is unavailable after deletion.

The migration chain verified:

1. `20261204_01_create_resumes`
2. `20261205_01_create_resume_extractions`
3. `20261205_02_create_job_matches`

No existing development database or user resume was modified or deleted.

## 8. ML/NLP Audit Results

**VERIFIED**

- PDF/DOCX text extraction
- Rule-based taxonomy matching
- Alias matching and evidence extraction
- Duplicate-free skill counting
- Short ambiguous-term context handling
- Required, preferred, and unspecified job-skill separation
- TF-IDF cosine scoring
- Lazy pretrained Sentence Transformer loading
- Skill coverage, compatibility score, and missing skills
- Fallback renormalization when semantic matching is unavailable

Compatibility components and weights:

- Skill coverage: 40%
- TF-IDF: 30%
- Semantic similarity: 30%
- Semantic unavailable: 57.14% skill and 42.86% TF-IDF

The Sentence Transformer is a pretrained external model, not a model trained by this project.

### Actual evaluation run

Command:

```powershell
cd backend
..\.venv312\Scripts\python.exe evaluation\run_evaluation.py
```

The actual run completed and produced:

- TF-IDF: precision 0.0, recall 0.0, F1 0.0, accuracy 0.4, reciprocal rank 1.0
- Sentence Transformer: precision 0.75, recall 1.0, F1 0.8571, accuracy 0.8, reciprocal rank 1.0
- Dataset: 20 manually labelled pairs

These labels measure apparent technical relevance, not hiring suitability or ground-truth candidate quality.

## 9. Security Audit Results

**VERIFIED** with limitations:

- PDF magic-header validation
- DOCX ZIP structure validation
- Upload extension and MIME validation
- Upload size limit
- Generated stored filenames
- Cross-platform original filename sanitization
- DOCX decompressed-size limits
- SQLAlchemy parameterized queries
- CORS configured through environment settings
- No API key or secret was introduced into source changes

Not claimed or verified:

- Full penetration testing
- Authentication/authorization
- Production secret management
- External vulnerability scan
- Full security certification

## 10. Dependency Audit Results

**VERIFIED**

- Backend dependencies are declared in `backend/requirements.txt`.
- Frontend dependencies and a committed `package-lock.json` are present.
- Backend tests ran under the existing Python 3.12.10 virtual environment.
- Frontend install state, tests, lint, and build are usable with Node/npm.

No dependency upgrade was performed without evidence of an incompatibility. The only dependency/setup documentation change was reproducible frontend installation via `npm ci`.

## 11. Automated Test Results

### Backend

```powershell
cd backend
..\.venv312\Scripts\python.exe -m pytest
```

Result: **56 passed, 0 failed, 0 skipped** after Resume Improvement implementation.

### Frontend

```powershell
cd frontend
npm run test
```

Result: **23 passed, 0 failed, 0 skipped** after Resume Improvement implementation.

## 12. TypeScript and Lint Results

```powershell
npm run lint
```

Result: **PASSED**

```powershell
npm run build
```

Result: **PASSED**

TypeScript compiler and Vite production build completed successfully.

## 13. Production Build Results

The frontend Vite production build completed successfully and emitted `dist/index.html` and bundled assets.

Docker image/build execution was **NOT VERIFIED** in this environment.

## 14. Fresh Setup Verification

**VERIFIED**

- Existing Python 3.12 virtual environment
- Backend pytest execution
- Alembic migration execution on an isolated database
- Backend Uvicorn startup
- Backend health endpoint
- Frontend tests, lint, and build

**NOT VERIFIED**

- A completely clean dependency installation
- Docker Compose startup
- PostgreSQL startup
- A manual cloned-repository setup from a new machine

No existing development database was overwritten.

## 15. End-to-End Verification

The API workflow was verified with an isolated temporary database and an isolated PDF fixture:

1. Backend health: `200 {"status":"ok"}`
2. PDF upload: `201`
3. PDF extraction: `200`
4. Detected skills: Python, FastAPI, Docker
5. Job match creation: `201`
6. Final compatibility score: `71.97` for the isolated test input
7. Resume delete: `204`
8. Resume lookup after deletion: `404`

PDF and DOCX upload/extraction behavior is covered by 45 automated backend tests. Browser-based manual navigation and visual workflows were **NOT VERIFIED**.

## 16. Documentation Changes

Changed setup documentation to use `npm ci` where a lock file is committed.

Existing documentation already accurately labels unsupported features as Coming Soon and identifies OCR, external model availability, and the 40/30/30 scoring behavior.

Evaluation report was regenerated by the actual evaluation script.

## 17. Remaining Issues

- Clean fresh-install verification was not completed.
- Docker Compose and PostgreSQL runtime verification were not completed.
- Browser/manual responsive-layout verification was not completed.
- Starlette emits one test-client deprecation warning.
- The evaluation dataset is small and manually labelled.
- TF-IDF evaluation produced weak precision/recall in the current dataset.

## 18. Known Limitations

- No OCR support.
- Semantic matching availability depends on model download/cache.
- No authentication or multi-user isolation is implemented.
- No external LLM service is enabled.
- The compatibility score is an aid, not an ATS score or hiring probability.
- No production security certification is claimed.

## 19. Final Project Status

- Repository audit: **VERIFIED**
- Backend: **VERIFIED**
- Frontend code/build/tests: **VERIFIED**
- Backend database migrations: **VERIFIED**
- ML/NLP implementation: **VERIFIED**
- Evaluation run: **VERIFIED**
- Security hardening review: **VERIFIED** with limitations
- Docker/PostgreSQL setup: **NOT VERIFIED**
- Browser manual E2E workflow: **NOT VERIFIED**
- Overall project status: **FIXED**

## 20. Phase 6 — Resume Improvement

The Resume Improvement page is implemented with the existing extracted resume
text and saved taxonomy skill evidence. It analyzes five section groups and
returns persisted, explainable wording suggestions. Exact route behavior,
heuristic categories, placeholders, and limitations are documented in
`docs/API_DOCUMENTATION.md`, `docs/ML_APPROACH.md`, and `docs/USER_GUIDE.md`.

The deterministic rules do not call an LLM and do not supply unsupported
experience, technical details, accomplishments, certifications, or metrics.
Bracketed text represents a user-completed placeholder and must be verified.

Verification:

- Backend: `..\\.venv312\\Scripts\\python.exe -m pytest` — **56 passed**.
- Frontend: `npm run test` — **23 passed**.
- Frontend: `npm run lint` — **passed**, no findings.
- Frontend: `npm run build` — **passed**, including TypeScript compilation.
- Isolated SQLite: `python -m alembic upgrade head` — **passed** through
  `20261206_02_create_resume_improvements`.
- Focused UI tests cover copy, saved result load, empty resume, loading, and
  retry/error behavior. API tests cover persistence, invalid IDs, and unreadable
  scanned resumes.

The test runner reports an existing Starlette/AnyIO deprecation warning. The
Pylance-selected environment did not resolve FastAPI/SQLAlchemy imports in the
API file; validation used the project's `.venv312` runtime where all backend
tests and migrations succeeded.
