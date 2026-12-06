# Phase 7 Interview Preparation Implementation Report

## Phase 7.1 quality improvements

The existing Interview Preparation workflow was improved without changing its
routes, database model, or persistence format.

- Added curated, deterministic technical questions and complete fresher-level
  answers for supported skills such as Python, Machine Learning, SQL, data
  structures, algorithms, NLP, computer vision, and reinforcement learning.
- Reworked HR answers to use verified resume/job facts where available and
  bracket unknown personal details instead of inventing motivations or stories.
- Added resume-section questions and project-specific prompts. Project method
  questions require the method to appear in that project's title or extracted
  description; missing contribution or outcome details are explicitly requested
  rather than fabricated.
- Attached relevant, deduplicated source lines to questions and labeled the
  knowledge basis (technical knowledge, resume evidence, job requirement,
  combined evidence, or personalization prompt).
- Added canonical-concept, exact, and near-duplicate filtering. Mixed questions
  are selected across available categories. The requested count is an upper
  bound when distinct supported questions are unavailable.
- Preserved `sample_answer` and added `simple_answer`, `important_points`,
  `interview_tip`, and `knowledge_basis`. Pydantic defaults adapt older stored
  question JSON without a database migration.
- Passed a saved job match's title to HR answer generation. Existing match
  ownership validation and latest-result persistence remain unchanged.
- Added frontend answer expand/collapse, copy, browser-local favorites,
  question/answer/evidence search, category and favorite filters, and text
  download. Loading, empty, error, and retry states remain available.

## Phase 7.2 technical topic diversity

### Root cause

The technical generator iterated skills in taxonomy/extraction order and
appended the entire question bank for each skill. The category selector then
returned the first requested number of questions. Python commonly appeared
first, so its bank filled a 10-question request before later skills were
considered. The prior implementation also discarded the requested difficulty
and had no banks for many skills already present in the taxonomy.

### Improvements

- Added curated three-level question banks and answer points/tips for C, C++,
  Java, JavaScript, R, Operating Systems, Computer Networks, DBMS, NumPy,
  Pandas, Matplotlib, scikit-learn, TensorFlow, PyTorch, OpenCV, Flask,
  FastAPI, HTML, CSS, Git, and GitHub.
- Mapped all 32 supported technical skill names to a bank and a visible topic
  group. Existing Python, SQL, data-structures, algorithms, OOP, AI/ML, NLP,
  and computer-vision banks are retained and labeled by difficulty.
- Replaced extraction-order selection with deterministic topic/skill
  round-robin scheduling and a request-size/coverage-based per-skill cap.
  Required job-skill topics receive extra slots; preferred and resume-only
  topics remain represented when the requested count permits.
- Reused the existing job-skill extractor's required/preferred priority.
  Job-only skills remain knowledge-preparation questions and explicitly state
  that they were not detected in the resume skills; a resume keyword mention
  is not presented as proof of practical experience.
- Kept concept and near-duplicate filtering across topics. A topic/difficulty
  label and job priority are included in technical question responses.
- Added frontend technical-topic coverage and topic filtering. Existing
  category selection, answer controls, and saved results are preserved.

## Question and answer methodology

The service uses curated question banks mapped to canonical skills already
detected in the resume or selected job description. It does not infer a skill
from a related skill and does not call an LLM. Technical answers explain the
concept independently from the candidate's evidence. Resume and job facts are
quoted and labeled; unsupported experience, personal details, contributions,
certifications, outcomes, and metrics remain placeholders or are omitted.

Questions are deduplicated using concept keys and normalized-token similarity.
Technical practice rotates by topic group and skill; required job topics get
additional selection weight. Mixed practice cycles across categories with
available distinct questions. Difficulty selects curated bank entries.
Fewer questions may be returned than requested rather than padding with
unsupported or repetitive prompts.

The Pydantic response schema was extended additively. No database migration or
persistence format change was necessary: new response fields are stored in the
existing JSON question list, while defaults support earlier saved records.

## Files changed across Phases 7.1 and 7.2

- `backend/app/services/interview_preparation_service.py`
- `backend/app/schemas/interview_preparation.py`
- `backend/app/api/interview_preparation.py`
- `backend/tests/test_interview_preparation.py`
- `frontend/src/components/InterviewPreparationPage.tsx`
- `frontend/src/components/InterviewPreparationPage.test.tsx`
- `frontend/src/types/resume.ts`
- `README.md`
- `docs/API_DOCUMENTATION.md`
- `docs/ML_APPROACH.md`
- `docs/USER_GUIDE.md`
- `PHASE_7_IMPLEMENTATION_REPORT.md`

## API endpoints

No new endpoints were added. The existing endpoints remain:

- `POST /resumes/{resume_id}/interview-preparation`
- `GET /resumes/{resume_id}/interview-preparation`

The POST response now additionally includes each question's simple answer,
important points, interview tip, knowledge-basis label, and evidence. The
legacy `sample_answer` property remains available. Technical questions also
include `skill_name`, `topic_group`, `difficulty_level`, and
`job_skill_priority`.

## Verification results

Executed on the current workspace:

- Backend: `.\.venv312\Scripts\python.exe -m pytest backend\tests -q` —
  **103 passed**, one
  third-party Starlette/AnyIO deprecation warning.
- Frontend: `npm test` — **35 passed** across 4 test files.
- Frontend lint: `npm run lint` — **passed**.
- TypeScript check: `npx tsc -b --pretty false` — **passed**.
- Production build: `npm run build` (`tsc -b && vite build`) — **passed**.
- Python syntax compilation with
  `.\.venv312\Scripts\python.exe -m py_compile` for the changed service,
  schema, API, and test modules — **passed**.
- Database migration verification was not applicable: no database columns,
  tables, or migration files changed.

Automated tests cover bank mapping and coverage for every requested technical
skill, all three difficulty levels, balanced topics, required/preferred job
priority, job-only skill labeling, technical answer quality, HR prompts,
project-specific question/evidence association, duplicate prevention,
mixed-category variety, legacy saved-question compatibility, API
persistence/refresh and job-match title use, and frontend topic
search/filter/favorite/copy/download/empty/error/loading behavior.

## Limitations and unverified behavior

- Questions remain curated templates; new or unrecognized technologies need
  explicit taxonomy and bank coverage. Nonstandard resume layouts may reduce
  question count or project grouping quality.
- Difficulty changes the bank selection, but not the amount of explanation
  inside each answer.
- Favorites persist in the current browser's local storage but are not synced
  to the backend or other browsers.
- Resume extraction can omit or rearrange source content; quoted evidence
  reflects extracted text and is not independently verified.
- No manual browser session was performed for this update. Automated frontend
  component tests and the production build passed.
