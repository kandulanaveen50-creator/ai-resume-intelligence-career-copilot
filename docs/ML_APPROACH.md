# Machine Learning Approach

## Implemented extraction and skill matching

PDF text is extracted with PyMuPDF and DOCX text with python-docx. Extracted
text is retained alongside normalized text, tokenized content, metadata, and
taxonomy skill matches. Technical skills use canonical names and aliases,
case-insensitive token-aware matching, and evidence snippets. Ambiguous short
terms such as C, R, Go, and SQL use context checks. This is explainable
rule-based matching, not a trained model.

## TF-IDF

The separate TF-IDF service uses scikit-learn `TfidfVectorizer` with 1-2 word
tokens, sublinear term frequency, lowercasing, whitespace normalization, and a
technical-term-preserving token pattern. It does not remove C, C++, C#, SQL,
JavaScript, or slash/dash based terms. Resume and job text are transformed and
compared with cosine similarity. The similarity is clamped and converted to a
0-100 score. Keyword matches and job keywords absent from the resume are also
returned.

## Sentence Transformers

The separate semantic service uses `all-MiniLM-L6-v2` by default. It is a
lightweight general-purpose pretrained sentence embedding model. It produces
approximately 384-dimensional embeddings and typically requires roughly
hundreds of megabytes of package/model storage, depending on cache state. The
model may download on first use. It is loaded through an in-process singleton
cache and is not loaded by normal unit tests. Set
`SEMANTIC_MODEL_ENABLED=false` to disable it or change
`SEMANTIC_MODEL_NAME`.

The service embeds resume text and the job description, calculates cosine
similarity, and maps the cosine result from [-1, 1] to [0, 100] with
`(cosine + 1) * 50`. Model initialization, unavailable text, or encoding errors
produce an explicit status and do not silently masquerade as TF-IDF.

This project did not train the pretrained model and makes no claim of model
training or production hiring accuracy.

## Skill coverage

The taxonomy extracts skills from the job description and classifies explicit
required and preferred sections where clear heuristics detect them. Skills
outside a detected section remain `unspecified` rather than being invented as
required or preferred. Alias matches map to the canonical skill name and repeated
occurrences do not multiply a skill. Evidence is preserved for explainability.

Skill coverage is the number of unique relevant (required plus unspecified)
job skills found in the resume divided by the number of unique relevant job
skills. Preferred skills are excluded from this denominator.

## Compatibility formula

Initial project-defined weights:

- Skill coverage: 40%
- TF-IDF: 30%
- Sentence Transformer: 30%

Final compatibility = `0.40 * skill coverage + 0.30 * TF-IDF + 0.30 * semantic`,
with all components represented on a 0-100 scale. The API includes original
weights, effective weights, component contributions, and fallback status.

If semantic scoring is unavailable or disabled, the service does not silently
redistribute the 30% weight. It transparently renormalizes the available
project weights to 57.14% skill coverage and 42.86% TF-IDF and records that
fallback explanation in the result.

These weights are implementation defaults, not scientifically validated hiring
weights. The output is a compatibility aid, not a real ATS score or hiring
probability.

## Career role recommendation engine

The career recommendation service uses an extensible role registry in
`app/nlp/career_roles.py`. It currently supports Junior AI/ML Engineer,
Machine Learning Engineer, Python Developer, Data Analyst, Data Scientist,
NLP Engineer, Computer Vision Engineer, Junior Software Engineer, and Backend
Python Developer mappings.

For each role, the service compares actual canonical resume skills against
required and preferred role skills. Relevant project evidence is extracted from
project sections and project-labelled lines. The role's configured project
keywords are also counted against the resume text.

Compatibility formula:

`0.50 * skill score + 0.25 * project relevance + 0.25 * resume keyword relevance`

Required skills receive 100 weight in skill score and preferred skills receive
70 weight. Project relevance is normalized from actual project snippets, and
keyword relevance is normalized to 0-100. Final scores are clamped to 0-100.
Roles with no matching skills are excluded.

Learning roadmaps contain only missing role skills and include a priority,
reason for the role, learning order, and practical project idea. Project ideas
are templates for learning; they are not claims about projects the candidate
has completed.

This engine is deterministic, local, and rule-based. It does not use an external
paid LLM and does not infer unmentioned work experience or certifications.

## Resume improvement intelligence

The improvement service consumes the existing extracted resume text and
persisted taxonomy skill/evidence records. It groups text under recognized
Professional Summary, Technical Skills, Education, Projects, and Experience
and Training headings. Experience aliases include Internship, Industrial
Training, Training, Work Experience, Professional Experience, employment, and
work-history variants. For unheaded content, the service only infers an
experience entry when a role term is paired nearby with a date range and an
organization marker or a structured organization/role/date line. Content
already under Education or Projects is not reclassified. Missing headings are
reported as "not identified," not as claims that the resume lacks that
information.

Deterministic checks cover selected vague opening phrases, repeated opening
verbs, narrowly defined grammar/wordiness patterns, unusually long descriptions,
technical details not present in the line's skill evidence, and bullets without
an explicit numeric/outcome indicator. Short or vague summaries can be refined
with taxonomy skills detected elsewhere in the resume; original role wording
is retained and evidence is attached. If no supporting detail exists, the
service removes only the broad descriptor or returns a clearly bracketed
prompt. Suggestions never supply metrics, skills, certifications, achievements,
tools, responsibilities, or project outcomes. Null, non-text, blank, and
marker-only or invisible evidence is filtered during analysis and response
validation. The frontend independently filters evidence and displays an
explicit no-snippets message when none remains.

Project feedback adds a deterministic checklist for problem/context, contribution,
taxonomy-detected technologies, method/implementation detail, and outcome text.
Present information is quoted from the extracted project section; missing items
are explicitly labeled and use prompts only to request user-verified details.
Outcome wording is not independently validated, and the system does not
reconstruct or rewrite a project description.

This is a heuristic writing aid, not a grammar model, factuality guarantee, or
LLM. Resume extraction is unchanged; section parsing retains the extracted
source wording for display. Extraction layout may not preserve all original
document structure, and the rule-based checks can miss issues or flag
acceptable wording. Users must verify every proposed change. Results are stored
as the latest analysis per resume and are refreshed by POST.

## Interview preparation

Interview practice is generated locally by deterministic templates and
curated technical question banks; it does not use a paid or external LLM. The
service uses the existing taxonomy skill extraction and job-description skill
extractor, plus its own section/project parser to associate complete,
deduplicated extracted lines with education, skills, projects, experience or
training, certifications, and job requirements. Technical questions are
available only for canonical skills in the question-bank mapping that are
actually detected; related skills are not inferred. Banks cover the supported
programming languages, data structures and algorithms, object-oriented
programming, operating systems, computer networks, DBMS/SQL, AI/ML topics,
NumPy/Pandas/Matplotlib/scikit-learn, TensorFlow/PyTorch/OpenCV, Flask/FastAPI,
HTML/CSS, and Git/GitHub.

Each answer includes a simple answer, key points, an interview tip, a
knowledge-basis label, and relevant resume/job evidence where present.
Technical answers are general concept explanations; resume/job facts are
separately labeled and quoted. Project-method questions require their method
to occur in the corresponding title or description. Unknown contributions,
personal motivations, challenges, and outcomes use clearly bracketed
personalization prompts. No employment history, certifications, metrics,
project results, or candidate experience are fabricated.

Exact/concept duplicates are removed by canonical concept keys; near-duplicate
wording is additionally filtered using tokenized question similarity.
Technical questions are interleaved by topic group and canonical skill rather
than following taxonomy extraction order. A per-skill limit is derived from
the requested count and supported skills. Required job skills receive two
selections per topic cycle; preferred and resume-only skills receive one. The
existing job-skill extractor supplies required/preferred priority. A job-only
skill is labeled as a job requirement and its answer says it was not detected
in extracted resume skills; a resume mention is not treated as proof of
practical experience.

Question cards carry curated beginner/intermediate/advanced labels, and the
requested difficulty filters the bank. Mixed practice is selected round-robin
across categories with available distinct questions. Requested counts (10, 15,
20, or 30) are upper bounds, so sparse evidence or a limited difficulty bank
can yield fewer questions. HR questions can still be generic when evidence is
sparse. The output is a practice aid, not verified candidate statements, a
prediction, or interview feedback. Results persist as the latest set per
resume.

## Evaluation

The labelled dataset is in `backend/evaluation/job_matching_pairs.json`. It
contains at least 20 resume/job pairs, manually assigned relevance labels,
expected matching skills, expected missing skills, and realistic categories.
Run:

```powershell
cd backend
.\.venv\Scripts\python.exe evaluation/run_evaluation.py
```

The relevance thresholds are project test settings: TF-IDF >= 50.0 and semantic
>= 65.0. Precision, recall, F1, and accuracy are computed against the manually
assigned binary relevance labels. The script additionally reports a reciprocal
rank for the ranked pair score list.

The actual comparison report is generated at `docs/EVALUATION_REPORT.md`. It
reports unavailable semantic metrics rather than inventing results if the model
cannot load.

## Limitations and bias

- The dataset is small and manually annotated.
- Labels measure apparent resume-description relevance, not candidate quality,
  suitability, eligibility, or hiring outcomes.
- Rule-based priority detection can miss nonstandard wording.
- TF-IDF is lexical and may miss paraphrases.
- Semantic embeddings can miss technical distinctions or show corpus bias.
- Skill extraction is taxonomy-dependent and does not infer unstated experience.
- The interface must not be used to make high-stakes employment decisions.
