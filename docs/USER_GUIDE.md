# User Guide

## Dashboard and navigation

The dashboard opens with data loaded from `GET /dashboard/summary`: stored
resume count, latest upload and processing state, taxonomy-detected skills, and
the five most recent saved job matches. No activity feed is shown because the
backend does not currently store activity events.

Use the responsive navigation to open Dashboard, My Resumes, Resume Analysis,
Job Matching, Skill Gap Analysis, Career Recommendations, and Resume
Improvement, Interview Preparation, and Settings. Navigation is reflected in
the URL, so workspace pages can be refreshed or opened directly.

## Resume management and extraction

1. Apply database migrations from the `backend` folder with
   `alembic upgrade head`.
2. Start the FastAPI backend and React frontend.
3. Open `http://localhost:5173` and choose a PDF or DOCX resume to upload.
4. Review the filename, format, size, upload date, and processing status in My
   Resumes. Expand a resume for its compact summary; the full resume text and
   skill evidence are not repeated on this management page.
5. Upload and manage any number of resumes in the configured workspace. The
   list loads all paginated results so every uploaded resume is available to
   the analysis tools. Refresh the list or delete an individual resume.
   Deletion requires confirmation and removes that file and its linked records
   from active application storage; backup/external retention is not verified.
6. Open Resume Analysis, select a resume, and choose Analyze Resume to view
   extracted text, categorized technical skills, occurrence counts, and
   evidence. Selecting a different resume clears the displayed content until
   that resume is analyzed.
7. Open Job Matching to submit a job description. Review the saved match and
   open Skill Gap Analysis to revisit missing required and preferred skills.
8. Open Career Recommendations or Resume Improvement and select a resume.
   Generate or refresh an analysis; saved results are reloaded when revisiting
   the page. Resume Improvement shows original text, proposed edits, evidence,
   explanations, and copy controls.
9. Open Interview Preparation, choose a completed resume, category, difficulty,
   and requested question count. Optionally select a saved job match or enter a
   job description; job-description-based practice requires one. Generate or
   refresh questions, then search/filter them, expand or collapse answers, save
   favorites in this browser, copy an answer, or download a text file.

Extraction runs synchronously during upload. A failed extraction does not
remove the uploaded resume; its processing status and error remain available
in the dashboard and API. Image-based PDFs may be reported as requiring OCR.
The application does not currently perform OCR.

The backend has no resume-count limit. Configure `MAX_UPLOAD_SIZE_MB` for the
per-file limit and `MAX_STORAGE_SIZE_MB` for the combined size of workspace
resumes (default 1024 MB) in `.env`. The current application is workspace-scoped
and does not provide user-account isolation.

Resume Improvement is a deterministic rule-based writing aid. It only proposes
limited clarity edits or prompts the user to add verifiable information. Text in
square brackets is a placeholder, not a generated resume fact. Review every
suggestion before applying it. Experience and training headings include common
internship and industrial-training variants; unheaded entries require matching
role, date, and organization evidence. Summary suggestions can use skills or
details explicitly detected elsewhere in the resume and do not invent facts.
Project feedback quotes available text and detected skills, then identifies
problem, contribution, implementation/method, or outcome details not found by
the rules. Add missing details only when accurate; outcome claims are not
independently verified. Empty evidence is shown as "No supporting evidence
snippets available."

Interview preparation uses deterministic question banks and extracted
resume/job evidence, not an LLM. Technical questions are balanced across
detected skill topics; required job skills receive additional selection
priority. The page shows topic coverage and supports filtering by topic.
Beginner, intermediate, and advanced selections use corresponding curated
questions. A skill mentioned in the resume is not proof of practical
experience; job-only questions are labeled as knowledge preparation. Each
question includes a simple answer, important points, a tip, and evidence/source
labels. Answers are practice material, not verified statements about your
experience. Replace bracketed prompts only with accurate details. Questions
are deduplicated; fewer questions may be returned when there is not enough
distinct supporting information. Favorites persist in this browser's local
storage; they are not synchronized to the backend or other browsers. The
latest generated set is saved per resume and reloads when revisiting the page.

## Settings

Settings profile details, preferred roles/location/employment types/domains,
default resume, and appearance are saved in this browser's local storage. They
are not synced to an account or backend. The default resume preselects the
resume-scoped workflows; preferred roles are also offered as job-title
suggestions in Job Matching. Light, dark, and system themes are supported.

The page's privacy section describes configured backend storage and lets you
request deletion of an individual resume through the existing delete workflow.
This removes it from active application storage and the linked database
records; it does not claim deletion from unverified backups or external
systems.

## Verification

Verify `http://localhost:8000/health` returns `{"status":"ok"}`. Interactive
API documentation is available at `http://localhost:8000/docs`.
