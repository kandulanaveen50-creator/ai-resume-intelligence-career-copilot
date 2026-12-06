# Architecture

The responsive React dashboard communicates with a modular FastAPI backend.
The backend separates routes, services, NLP, ML, database models, schemas, and
utilities. The dashboard summary aggregates persisted resume and job-match data;
resume extraction and job matching use the existing resume-scoped APIs.
Each upload receives a UUID and owns its extraction, skill evidence, and
resume-scoped analyses. Resume deletion cascades to only that resume's linked
records. There is no resume-count cap; file-size and aggregate workspace storage
limits are configured with `MAX_UPLOAD_SIZE_MB` and `MAX_STORAGE_SIZE_MB`.
The current deployment has a shared configured workspace, not authenticated
per-user data isolation.
The frontend uses URL-backed navigation for each workspace module. Workspace
profile/job preferences and theme are browser-local because the backend has no
authentication or user profile/settings API.

```mermaid
flowchart LR
    UI[React Dashboard] --> API[FastAPI Routes]
    UI --> LocalPrefs[(Browser local storage)]
    API --> Dashboard[Dashboard Summary]
    API --> Resume[Resume API]
    API --> Matching[Job Matching API]
    API --> Career[Career Recommendation API]
    API --> Improvement[Resume Improvement API]
    API --> Interview[Interview Preparation API]
    Resume --> Extract[Document Extraction]
    Matching --> NLP[Skills Taxonomy]
    Matching --> ML[TF-IDF and Sentence Transformers]
    Dashboard --> DB[(PostgreSQL / SQLite)]
    Extract --> DB
    Matching --> DB
    Career --> RoleRegistry[Extensible Role Registry]
    Career --> DB
    Improvement --> ImprovementRules[Deterministic Writing Rules]
    Improvement --> DB
    Interview --> InterviewRules[Evidence-Grounded Question Templates]
    Interview --> DB
```

Career recommendations use the existing completed resume extraction and taxonomy
skills. Resume Improvement uses extracted text and evidence from the same
extraction record, applies deterministic writing rules, and persists the current
analysis per resume. Interview preparation uses the same completed extraction,
reuses existing project and job-skill extraction helpers, and persists the
latest generated question set per resume. It is template-based and does not
call an LLM.

My Resumes is responsible for file upload, listing, refresh, and deletion. Its
expanded view requests only the existing processing-status and skills
endpoints, showing a compact summary rather than extracted text or full skill
evidence. Resume Analysis is the only page that requests and displays the full
persisted extraction, and does so after the user selects a resume and chooses
Analyze. No duplicate analysis record or backend endpoint is introduced.

The Settings page persists profile fields, job preferences, default resume ID,
and theme in local storage. The default resume is reused to preselect
resume-scoped workflows, and preferred roles are supplied as Job Matching title
suggestions. Resume deletion continues through the existing delete endpoint and
cascades to associated records in the configured active database; backup or
external-system retention is not asserted.

Resume list requests are paginated by the API, but the frontend follows all
pages so any uploaded resume remains available in the analysis and career-tool
selectors. Pagination limits are per request, not a total resume-count limit.
