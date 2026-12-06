# API Documentation

Interactive documentation is available at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Reports backend availability |
| POST | `/resumes/upload` | Validate and store a PDF/DOCX, then synchronously extract its text and skills |
| GET | `/resumes` | List resumes with `limit` and `offset` pagination, including processing state |
| GET | `/resumes/{resume_id}` | Retrieve one resume record, including processing state |
| GET | `/resumes/{resume_id}/extraction` | Retrieve extracted/normalized text, metadata, skills, and extraction errors |
| GET | `/resumes/{resume_id}/skills` | Retrieve explainable skill matches and evidence |
| GET | `/resumes/{resume_id}/processing` | Retrieve extraction state and processing metadata |
| DELETE | `/resumes/{resume_id}` | Delete a resume, its stored file, and its extraction record |
| GET | `/dashboard/summary` | Retrieve persisted resume counts, latest resume skills, and recent matches |
| POST | `/resumes/{resume_id}/matches` | Validate a job description, run matching, and persist the result |
| GET | `/resumes/{resume_id}/matches` | List saved job matches for a resume, newest first |
| GET | `/job-matches/{match_id}` | Retrieve a specific saved job match |
| DELETE | `/job-matches/{match_id}` | Delete a saved job match |
| POST | `/resumes/{resume_id}/recommendations?limit=5` | Generate and persist explainable career role recommendations |
| GET | `/resumes/{resume_id}/recommendations` | Retrieve persisted career recommendations |
| POST | `/resumes/{resume_id}/improvement` | Analyze and persist resume improvement suggestions |
| GET | `/resumes/{resume_id}/improvement` | Retrieve persisted resume improvement analysis |
| POST | `/resumes/{resume_id}/interview-preparation` | Generate and persist personalized interview practice |
| GET | `/resumes/{resume_id}/interview-preparation` | Retrieve the latest saved interview preparation |

## Upload and extraction behavior

Successful file validation and storage returns `201 Created`. Extraction runs
synchronously after storage. The returned resume includes `processing_status`
(`completed` or `failed`) and a `processing_error` when extraction fails; the
uploaded resume remains available for management. Invalid/unsupported uploads
return `400`. Missing resume IDs return `404`. Extraction and skills endpoints
return `409` if the resume has no persisted extraction result.

PDFs with little or no extractable text are marked as requiring OCR when their
page content indicates scanned/image-based content. OCR is not performed.
DOCX extraction includes paragraphs and table text. Skill results are
taxonomy-based matches with category, occurrences, aliases, and text evidence;
they are not model-generated recommendations.

## Dashboard summary

`GET /dashboard/summary` returns counts and recent records read from the database:

- total stored resumes
- resume processing counts
- latest uploaded resume
- taxonomy skills detected on that resume
- up to five most recent saved job matches

The backend does not currently record a recent-activity feed, so no activity
items are included.

## Job match input and output

`POST /resumes/{resume_id}/matches` accepts:

```json
{
  "job_title": "Python Developer",
  "company": "Example",
  "job_description": "Required Python and PostgreSQL. Preferred Docker."
}
```

The description must contain at least 20 non-padding characters and no more
than 20,000 characters. Job title and company are optional. The resume must have
a completed extraction. The response includes matched and missing skills,
required/preferred/unspecified classifications, evidence, TF-IDF and semantic
scores, skill coverage, effective and original weights, component contributions,
recommendations, model status, and creation timestamp.

If Sentence Transformer loading fails or is disabled, `semantic_score` is
`null`, `semantic_status` explains the state, and the effective fallback weights
are explicitly renormalized between skill coverage and TF-IDF.

## Career recommendations

Career recommendations are generated from the selected resume's completed
extraction, canonical taxonomy skills, evidence snippets, and project/role
keywords. `POST /resumes/{resume_id}/recommendations` accepts an optional
`limit` query parameter from 1 to 10 and persists one result set per resume.
Refreshing replaces that persisted result set.

Each role includes:

- title and compatibility score
- matching skills and missing skills
- important missing skills
- relevant resume project evidence
- explanation reasons
- skills to improve
- ordered learning roadmap items
- score component breakdown

The recommendation formula is:

`0.50 * skill score + 0.25 * project relevance + 0.25 * resume keyword relevance`

Required role skills receive full weight and preferred role skills receive 70%
weight in skill score. Project relevance is based only on project evidence found
in project sections or lines containing "project". Keyword relevance counts the
role's configured project keywords in the resume text. Missing scores never
invent or assume that a skill is present.

The response is an explainable compatibility aid and is not a hiring probability
or guarantee of readiness.

## Resume improvement

`POST /resumes/{resume_id}/improvement` analyzes a resume's completed extracted
text and saved taxonomy skill evidence. It stores one current analysis per
resume and returns a structured overall summary with Professional Summary,
Technical Skills, Education, Projects, and Experience and Training sections.
Calling POST again refreshes the stored analysis. GET retrieves the last
analysis; it returns `404` until POST has been run. A missing resume returns
`404`; a resume without completed readable extraction returns `409`.

Suggestions include category, severity, original and proposed text, an
explanation, and relevant extraction evidence. The deterministic service checks
selected vague openers, repeated bullet verbs, narrow grammar/clarity patterns,
long descriptions, and whether technical detail or a measurable outcome is
present in a bullet. It does not create claims or supply numeric impact. Where
information is missing, bracketed prompts ask the user to add only verified
details. Experience recognition includes internship, industrial training,
training, work-experience, and professional-experience headings. Unheaded
entries are recognized only when role, date-range, and organization-format
evidence agree; Education and Projects content is not treated as employment.
Short or vague summaries can use skills detected elsewhere in the extracted
resume, without adding unsupported role responsibilities or outcomes. Invalid
null, non-text, whitespace-only, marker-only, and invisible evidence entries
are omitted from API responses, including persisted analyses created before
this validation. Project suggestions distinguish quoted source wording and
taxonomy-detected technologies from fields not identified in the extracted
text: problem addressed, contribution, implementation/method, and outcomes.
Outcome statements are not independently verified. Missing fields are prompts,
not claims. The endpoint does not call an external LLM and does not modify the
stored extracted resume text.

## Interview preparation

`POST /resumes/{resume_id}/interview-preparation` accepts:

```json
{
  "category": "project_based",
  "difficulty": "intermediate",
  "question_count": 10,
  "job_match_id": null,
  "job_description": null
}
```

Categories are `technical`, `hr`, `resume_based`, `project_based`,
`job_description_based`, and `mixed`. Difficulty is `beginner`, `intermediate`,
or `advanced`; question counts are limited to 10, 15, 20, or 30. A saved job
match or manual job description may be supplied, but not both. The
`job_description_based` category requires one of those sources. A selected
saved match must belong to the requested resume. Job descriptions must contain
at least 20 non-padding characters and at most 20,000 characters.

The response contains the selected category/difficulty/requested count,
generated questions, answers, and a factuality disclaimer. Each question
includes `category`, `question`, `simple_answer` (also retained as
`sample_answer` for compatibility), `important_points`, `interview_tip`,
`knowledge_basis`, `evidence`, and, for technical questions, `skill_name`,
`topic_group`, `difficulty_level`, and `job_skill_priority`. The knowledge
basis distinguishes general technical knowledge, resume evidence, job
requirements, both resume and job evidence, personalization prompts, and older
saved records.

The deterministic service uses curated technical question/answer banks only
for canonical skills actually detected in the resume or selected job
description. The banks cover the supported programming, core-CS, AI/ML,
data-science library, web framework, and version-control skills. Resume/project
questions use relevant extracted lines; project
method questions are emitted only when their method is present in that
project's title or description. HR questions use verified resume/job facts
where available and explicitly bracket unknown personal details. It does not
call an LLM. Exact/concept duplicates and near-duplicate wording are removed;
technical questions are interleaved by topic group and skill, with a
per-skill cap derived from the requested count and available supported skills.
Required job skills get two slots per topic-selection cycle; preferred and
resume-only topics get one. Mixed-category output is distributed across
available categories. The
requested question count is an upper bound: if there are not enough
distinct, evidence-supported candidates, fewer are returned rather than
repeating or inventing content. Difficulty selects curated beginner,
intermediate, or advanced questions. A resume mention is not treated as proof
of hands-on experience; a job-only skill is labeled as a knowledge-preparation
topic and its answer explicitly says it was not detected in the resume skills.

Answers distinguish general technical knowledge from candidate evidence.
Bracketed text requests user-verified details; no unsupported experience,
contribution, certification, result, or metric is added. The output is
practice material, not verified claims or interview feedback.

The latest result is persisted per resume. Repeating POST replaces that
resume's saved result; GET returns it after a page refresh and responds with
`404` until the first generation. A missing resume returns `404`; a resume
without completed readable extraction returns `409`. Invalid category,
difficulty, count, or job-description source returns `422`.
