# Database Schema

The `resumes` entity stores uploaded file metadata. The
`resume_extractions` entity stores extraction and skill-analysis results.
Both are created and updated through Alembic migrations.

## `resumes`

| Column | Type | Purpose |
|---|---|---|
| id | String(36) | UUID primary key |
| original_filename | String(255) | User-provided filename |
| stored_filename | String(255) | Private generated storage name |
| file_type | String(20) | `pdf` or `docx` |
| mime_type | String(100) | Validated MIME type |
| size_bytes | Integer | Stored file size |
| status | String(30) | Upload status |
| created_at | DateTime | Upload timestamp |
| updated_at | DateTime | Last update timestamp |

## `resume_extractions`

| Column | Type | Purpose |
|---|---|---|
| resume_id | String(36) | Primary key and cascading foreign key to `resumes.id` |
| processing_status | String(20) | `completed` or `failed` extraction state |
| extracted_text | Text, nullable | Original extracted text |
| normalized_text | Text, nullable | Whitespace-normalized text used for matching |
| skills | JSON | Explainable taxonomy matches, including evidence |
| extraction_metadata | JSON | Document and processing metadata |
| page_count | Integer, nullable | PDF page count; null for DOCX |
| error_code | String(60), nullable | Stable extraction error identifier |
| error_message | Text, nullable | Human-readable extraction error |
| created_at | DateTime | Result creation timestamp |
| updated_at | DateTime | Last result update timestamp |

`resume_id` is the primary key, so each resume has at most one persisted
extraction result. Deleting a resume cascades to its extraction record. Resume
files remain in private filesystem storage and are not stored in these tables.

SQLite is the local fallback. PostgreSQL is the production target.

## `resume_improvements`

Stores one latest rule-based writing analysis per resume, with a cascading
foreign key to `resumes.id`.

| Column | Type | Purpose |
|---|---|---|
| resume_id | String(36) | Primary key and cascading foreign key |
| summary | JSON | Aggregate count and section coverage |
| sections | JSON | Original section text, detected skills, and suggestions |
| disclaimer | String(500) | Safety note about placeholders and verification |
| generated_at | DateTime | Last analysis timestamp |

The analysis is regenerated on POST and fetched from persistence on GET. It does
not modify the uploaded resume or its original extracted text.

## `interview_preparations`

Stores one latest deterministic interview practice set per resume. The
`resume_id` primary key cascades when its resume is deleted; an optional saved
job match reference is set to null when that match is deleted.

| Column | Type | Purpose |
|---|---|---|
| resume_id | String(36) | Primary key and cascading foreign key |
| job_match_id | String(36), nullable | Optional job context, set null on match deletion |
| category | String(40) | Selected interview category |
| difficulty | String(20) | Selected question difficulty |
| question_count | Integer | Requested count: 10, 15, 20, or 30 |
| questions | JSON | Questions, sample answers, categories, and evidence snippets |
| disclaimer | String(500) | Verification and deterministic-generation notice |
| generated_at | DateTime | Last generation timestamp |

POST replaces the existing result for that resume; GET reloads it. The record
does not modify resume extraction or job-match scores.

## `job_matches`

The `job_matches` table stores one persisted result per submitted job
description. `resume_id` is a cascading foreign key to `resumes.id`.

| Column | Type | Purpose |
|---|---|---|
| id | String(36) | UUID primary key |
| resume_id | String(36) | Associated resume |
| job_title | String(255), nullable | Optional user-provided title |
| company | String(255), nullable | Optional user-provided company |
| job_description | Text | Submitted description |
| extracted_job_skills | JSON | Taxonomy skills and priorities |
| matched_skills | JSON | Unique matched resume/job skills |
| missing_required_skills | JSON | Explicitly required missing skills |
| missing_preferred_skills | JSON | Explicitly preferred missing skills |
| missing_unspecified_skills | JSON | Skills without invented priority |
| partially_matched_skills | JSON | Reserved for clear future partial-match rules |
| keyword_matches | JSON | Job terms also present in resume |
| missing_keywords | JSON | Job terms absent from resume |
| tfidf_score | Float | 0-100 TF-IDF cosine score |
| semantic_score | Float, nullable | 0-100 semantic score or null |
| skill_coverage_score | Float | 0-100 unique relevant-skill coverage |
| final_compatibility_score | Float | 0-100 explainable weighted score |
| scoring_weights | JSON | Project and effective weights |
| score_explanation | JSON | Component and fallback explanation |
| recommendations | JSON | Actionable, non-fabricating suggestions |
| model_name | String(255), nullable | Sentence Transformer model name |
| matching_method | String(100) | TF-IDF and semantic status label |
| semantic_status | String(30) | available, unavailable, disabled, or insufficient_text |
| semantic_error | Text, nullable | Human-readable semantic failure |
| created_at | DateTime | Match creation timestamp |
