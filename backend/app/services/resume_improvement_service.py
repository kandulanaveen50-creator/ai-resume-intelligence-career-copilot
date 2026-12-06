import re
from collections import Counter
from typing import Any


SECTION_HEADINGS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "professional_summary",
        "Professional Summary",
        ("professional summary", "summary", "profile", "career objective"),
    ),
    (
        "technical_skills",
        "Technical Skills",
        ("technical skills", "skills", "technologies", "tech stack", "technical stack"),
    ),
    (
        "education",
        "Education",
        ("education", "academic background", "certifications"),
    ),
    (
        "projects",
        "Projects",
        ("projects", "selected projects", "academic projects"),
    ),
    (
        "experience_training",
        "Experience and Training",
        (
            "experience and training",
            "experience & training",
            "experience",
            "work experience",
            "professional experience",
            "employment",
            "employment history",
            "work history",
            "career history",
            "internship",
            "internships",
            "internship experience",
            "industrial training",
            "training",
            "training experience",
            "apprenticeship",
            "apprenticeships",
        ),
    ),
)

BULLET_PREFIX = re.compile(r"^\s*(?:[-*•▪]\s*)?")
WEAK_OPENERS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"^worked on\b", re.IGNORECASE), "Contributed to"),
    (re.compile(r"^helped with\b", re.IGNORECASE), "Supported"),
    (re.compile(r"^assisted with\b", re.IGNORECASE), "Supported"),
    (re.compile(r"^participated in\b", re.IGNORECASE), "Contributed to"),
    (re.compile(r"^involved in\b", re.IGNORECASE), "Contributed to"),
)
FILLER_REPLACEMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bin order to\b", re.IGNORECASE), "to"),
    (re.compile(r"\bdue to the fact that\b", re.IGNORECASE), "because"),
    (re.compile(r"\butili[sz]ed\b", re.IGNORECASE), "used"),
    (re.compile(r"\butili[sz]es\b", re.IGNORECASE), "uses"),
    (re.compile(r"\butili[sz]ing\b", re.IGNORECASE), "using"),
    (re.compile(r"\butili[sz]e\b", re.IGNORECASE), "use"),
)
GRAMMAR_REPLACEMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bi\b"), "I"),
    (re.compile(r"([.!?])\1+"), r"\1"),
)
VAGUE_DESCRIPTORS = re.compile(
    r"\b(?:hard[- ]working|motivated|passionate|results[- ]driven|"
    r"team player|go[- ]getter)\b",
    re.IGNORECASE,
)
METRIC_PATTERN = re.compile(r"(?:\d+(?:[.,]\d+)?\s*%?|\b(?:increased|reduced|saved|grew)\s+\d+)", re.I)
ACTION_START = re.compile(
    r"^\s*(?:[-*•▪]\s*)?([A-Za-z][A-Za-z'-]*)\b"
)
EMPLOYMENT_ROLE_PATTERN = re.compile(
    r"\b(?:intern(?:ship)?|trainee|apprentice|engineer|developer|analyst|"
    r"assistant|associate|consultant|technician|manager|coordinator|"
    r"specialist|researcher|instructor|designer|administrator|accountant|"
    r"operator|volunteer|executive)\b",
    re.IGNORECASE,
)
DATE_RANGE_PATTERN = re.compile(
    r"\b(?:"
    r"(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}|"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)\s+(?:19|20)\d{2}|"
    r"(?:19|20)\d{2}"
    r")\s*(?:[-–—]|\bto\b)\s*(?:"
    r"(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}|"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)\s+(?:19|20)\d{2}|"
    r"(?:19|20)\d{2}|present|current|now"
    r")\b",
    re.IGNORECASE,
)
ORGANIZATION_PATTERN = re.compile(
    r"\b(?:company|organization|organisation|employer)\s*:"
    r"|\b(?:incorporated|inc\.?|llc|ltd\.?|limited|corp\.?|corporation|"
    r"technologies|solutions|systems|laboratories|labs|agency|foundation)\b",
    re.IGNORECASE,
)
PROJECT_CONTENT_PATTERN = re.compile(r"\bprojects?\b", re.IGNORECASE)
INVALID_EVIDENCE_TEXT = {"null", "none", "undefined"}


def _heading(line: str) -> tuple[str, str] | None:
    cleaned = re.sub(r"^\s*[-*•▪]+\s*", "", line).strip()
    folded = cleaned.casefold()
    for key, _, aliases in SECTION_HEADINGS:
        for alias in aliases:
            if folded == alias:
                return key, ""
            match = re.fullmatch(re.escape(alias) + r"\s*[:\-]\s*(.*)", cleaned, re.IGNORECASE)
            if match:
                return key, match.group(1).strip()
    return None


def _clean_evidence(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    cleaned: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        snippet = item.strip()
        if (
            not snippet
            or not any(character.isalnum() for character in snippet)
            or snippet.casefold() in INVALID_EVIDENCE_TEXT
            or re.fullmatch(r"[-*•▪·\s]+", snippet)
        ):
            continue
        cleaned.append(snippet)
    return list(dict.fromkeys(cleaned))


def _unheaded_employment_lines(lines: list[str]) -> set[int]:
    unheaded: set[int] = set()
    current: str | None = None
    for index, line in enumerate(lines):
        heading = _heading(line)
        if heading:
            current = heading[0]
        elif current is None:
            unheaded.add(index)

    inferred: set[int] = set()
    for index in unheaded:
        if not EMPLOYMENT_ROLE_PATTERN.search(lines[index]):
            continue
        context = [
            neighbor
            for neighbor in range(max(0, index - 2), min(len(lines), index + 3))
            if neighbor in unheaded
        ]
        if any(PROJECT_CONTENT_PATTERN.search(lines[item]) for item in context):
            continue
        date_indices = [
            item for item in context if DATE_RANGE_PATTERN.search(lines[item])
        ]
        organization_indices = [
            item for item in context if ORGANIZATION_PATTERN.search(lines[item])
        ]
        has_dates = any(DATE_RANGE_PATTERN.search(lines[item]) for item in context)
        has_organization = any(
            ORGANIZATION_PATTERN.search(lines[item]) for item in context
        )
        structured_entry = False
        structured_indices: set[int] = set()
        for item in context:
            fields = [
                field.strip()
                for field in re.split(r"\s*[|·]\s*", lines[item])
                if field.strip()
            ]
            if len(fields) >= 3:
                structured_entry = (
                    any(EMPLOYMENT_ROLE_PATTERN.search(field) for field in fields)
                    and any(DATE_RANGE_PATTERN.search(field) for field in fields)
                    and any(
                        not EMPLOYMENT_ROLE_PATTERN.search(field)
                        and not DATE_RANGE_PATTERN.search(field)
                        for field in fields
                    )
                )
            if structured_entry:
                structured_indices.add(item)
                break

        if has_dates and (has_organization or structured_entry):
            inferred.add(index)
            inferred.update(date_indices)
            inferred.update(organization_indices)
            inferred.update(structured_indices)
    return inferred


def _parse_sections(text: str) -> dict[str, list[str]]:
    sections = {key: [] for key, _, _ in SECTION_HEADINGS}
    lines = text.splitlines()
    current: str | None = None
    for line in lines:
        heading = _heading(line)
        if heading:
            current, inline_content = heading
            if inline_content:
                sections[current].append(inline_content)
            continue
        if current:
            sections[current].append(line)

    for index in sorted(_unheaded_employment_lines(lines)):
        if lines[index].strip():
            sections["experience_training"].append(lines[index])
    return sections


def _skill_evidence(
    line: str,
    skills: list[dict[str, Any]],
) -> tuple[list[str], list[str]]:
    folded_line = line.casefold()
    names: list[str] = []
    evidence: list[str] = []
    for skill in skills:
        if not isinstance(skill, dict):
            continue
        raw_name = skill.get("name", "")
        if not isinstance(raw_name, str):
            continue
        name = raw_name.strip()
        if not name:
            continue
        aliases = skill.get("aliases", [])
        if not isinstance(aliases, list):
            aliases = []
        terms = [
            name,
            *(
                alias.strip()
                for alias in aliases
                if isinstance(alias, str) and alias.strip()
            ),
        ]
        if name and any(term.casefold() in folded_line for term in terms):
            names.append(name)
            evidence.extend(_clean_evidence(skill.get("evidence")))
    return list(dict.fromkeys(names)), list(dict.fromkeys(evidence))[:5]


def _suggestion(
    category: str,
    severity: str,
    original: str,
    proposed: str,
    explanation: str,
    evidence: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "category": category,
        "severity": severity,
        "original_text": original,
        "suggested_text": proposed,
        "explanation": explanation,
        "evidence": _clean_evidence(evidence),
    }


def _preserve_initial_case(original: str, replacement: str) -> str:
    if original[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def _analyze_clarity(
    line: str,
    skills: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    suggestions: list[dict[str, Any]] = []
    prefix_match = BULLET_PREFIX.match(line)
    prefix = prefix_match.group(0) if prefix_match else ""
    content = line[len(prefix):].strip()
    if not content:
        return suggestions

    _, evidence = _skill_evidence(content, skills)
    for pattern, replacement in WEAK_OPENERS:
        match = pattern.match(content)
        if match:
            proposed = prefix + replacement + content[match.end():]
            suggestions.append(_suggestion(
                "vague_wording",
                "medium",
                line,
                proposed,
                "Uses a more direct, neutral opening while retaining the original stated contribution. Add no detail that is not supported by your experience.",
                evidence,
            ))
            break

    cleaned = content
    grammar_cleaned = cleaned
    for pattern, replacement in GRAMMAR_REPLACEMENTS:
        grammar_cleaned = pattern.sub(replacement, grammar_cleaned)
    if grammar_cleaned != cleaned:
        suggestions.append(_suggestion(
            "grammar",
            "low",
            line,
            prefix + grammar_cleaned,
            "Corrects a limited, unambiguous capitalization or repeated-punctuation issue.",
            evidence,
        ))
        cleaned = grammar_cleaned
    filler_changed = False
    for pattern, replacement in FILLER_REPLACEMENTS:
        cleaned, count = pattern.subn(
            lambda match: _preserve_initial_case(match.group(0), replacement),
            cleaned,
        )
        filler_changed = filler_changed or count > 0
    if filler_changed:
        suggestions.append(_suggestion(
            "clarity",
            "low",
            line,
            prefix + cleaned,
            "Removes wordy phrasing without changing the stated facts.",
            evidence,
        ))
    return suggestions


def _analyze_bullet(
    line: str,
    skills: list[dict[str, Any]],
    include_completeness_prompts: bool = True,
) -> list[dict[str, Any]]:
    suggestions = _analyze_clarity(line, skills)
    prefix_match = BULLET_PREFIX.match(line)
    prefix = prefix_match.group(0) if prefix_match else ""
    content = line[len(prefix):].strip()
    if not content:
        return suggestions

    skill_names, evidence = _skill_evidence(content, skills)

    if len(content) > 220:
        proposed = (
            "[Consider splitting into shorter, fact-preserving bullets]\n"
            + line
        )
        suggestions.append(_suggestion(
            "structure",
            "medium",
            line,
            proposed,
            "This description is unusually long. Split it around distinct actions, preserving all facts and avoiding new claims.",
            evidence,
        ))

    if include_completeness_prompts and not skill_names and len(content.split()) >= 5:
        suggestions.append(_suggestion(
            "missing_technical_detail",
            "low",
            line,
            f"{prefix}[Add a tool or technical detail only if you actually used it] {content}",
            "The existing skill evidence does not identify a technical detail in this line. Add only a tool or method that the resume author can verify.",
            evidence,
        ))

    if (
        include_completeness_prompts
        and not METRIC_PATTERN.search(content)
        and len(content.split()) >= 6
    ):
        suggestions.append(_suggestion(
            "measurable_impact",
            "low",
            line,
            f"{line} [Add a verified metric or outcome only if available]",
            "No measurable outcome is stated. Include a number or outcome only when it is accurate and can be verified; otherwise keep the original.",
            evidence,
        ))
    return suggestions


PROJECT_ACTION_VERBS = {
    "assisted",
    "automated",
    "built",
    "created",
    "designed",
    "developed",
    "implemented",
    "improved",
    "integrated",
    "maintained",
    "optimized",
    "tested",
    "trained",
    "used",
    "worked",
}
PROJECT_PROBLEM_PATTERN = re.compile(
    r"\b(?:problem|challenge|need)\s*[:\-]\s*[^.;]+"
    r"|\bto\s+(?:solve|address|prevent|reduce)\s+[^.;]+",
    re.IGNORECASE,
)
PROJECT_IMPLEMENTATION_PATTERN = re.compile(
    r"\b(?:using|via|through|implemented|integrated|deployed|configured|tested|"
    r"trained|optimized|automated)\b|\b(?:method|implementation)\s*[:\-]",
    re.IGNORECASE,
)
PROJECT_OUTCOME_PATTERN = re.compile(
    r"\b(?:result|outcome)\s*[:\-]|\b(?:increased|reduced|improved|saved|grew|"
    r"achieved|delivered)\b.{0,50}\b\d+(?:[.,]\d+)?\b"
    r"|\b\d+(?:[.,]\d+)?\s*(?:%|percent|users?|requests?|records?|"
    r"transactions?|queries|milliseconds?|seconds?|minutes?|hours?|"
    r"accuracy|precision|recall|items?)\b",
    re.IGNORECASE,
)


def _project_guidance(
    lines: list[str],
    skills: list[dict[str, Any]],
) -> dict[str, Any] | None:
    project_lines = [line for line in lines if line.strip()]
    if not project_lines:
        return None

    skill_names: list[str] = []
    for line in project_lines:
        detected, _ = _skill_evidence(line, skills)
        skill_names.extend(detected)
    skill_names = list(dict.fromkeys(skill_names))

    problem_lines = [
        line for line in project_lines if PROJECT_PROBLEM_PATTERN.search(line)
    ]
    contribution_lines = [
        line
        for line in project_lines
        if (match := ACTION_START.match(line))
        and match.group(1).casefold() in PROJECT_ACTION_VERBS
    ]
    implementation_lines = [
        line
        for line in project_lines
        if PROJECT_IMPLEMENTATION_PATTERN.search(line)
    ]
    outcome_lines = [
        line
        for line in project_lines
        if PROJECT_OUTCOME_PATTERN.search(line)
    ]

    def field_status(label: str, matches: list[str], missing_prompt: str) -> str:
        if matches:
            quoted = " | ".join(_clean_evidence(matches)[:2])
            return f"- {label} (wording in extracted text; not independently verified): {quoted}"
        return f"- {label}: Not identified in extracted project text. [{missing_prompt}]"

    present_skills = (
        f"- Technologies detected in project text: {', '.join(skill_names)}"
        if skill_names
        else "- Technologies/methods: Not explicitly detected in project text. "
        "[Name only tools or methods actually used.]"
    )
    suggested_text = "\n".join([
        "Project detail review (guidance only; this is not a rewritten project description):",
        field_status(
            "Problem addressed",
            problem_lines,
            "State the problem or need only if it is accurate.",
        ),
        field_status(
            "Personal contribution",
            contribution_lines,
            "Describe your contribution only if it is supported by your experience.",
        ),
        present_skills,
        field_status(
            "Methods/implementation details",
            implementation_lines,
            "Add implementation or method details only if you actually used them.",
        ),
        field_status(
            "Results/outcomes",
            outcome_lines,
            "Add a result only if it is verifiable; otherwise omit it.",
        ),
    ])
    return _suggestion(
        "structure",
        "medium",
        "\n".join(project_lines),
        suggested_text,
        (
            "The present items quote the extracted project text or list skills "
            "detected in it. Items marked Not identified are not claims; add "
            "details only when accurate. Any stated result has not been "
            "independently verified."
        ),
        project_lines,
    )


def _summary_suggestion(
    lines: list[str],
    parsed: dict[str, list[str]],
    skills: list[dict[str, Any]],
) -> dict[str, Any] | None:
    summary_lines = [line for line in lines if line.strip()]
    if not summary_lines:
        return None

    supporting_sections = ("technical_skills", "projects", "experience_training")
    supporting_lines = [
        line
        for key in supporting_sections
        for line in parsed[key]
        if line.strip()
    ]
    supported_skills: list[str] = []
    for line in supporting_lines:
        names, _ = _skill_evidence(line, skills)
        supported_skills.extend(names)
    supported_skills = list(dict.fromkeys(supported_skills))

    summary_text = "\n".join(summary_lines)
    summary_skills = {
        name.casefold()
        for line in summary_lines
        for name in _skill_evidence(line, skills)[0]
    }
    new_skills = [
        name for name in supported_skills if name.casefold() not in summary_skills
    ]
    has_vague_wording = bool(VAGUE_DESCRIPTORS.search(summary_text))
    if not has_vague_wording and (not new_skills or len(summary_text.split()) > 30):
        return None

    original = next(
        (line for line in summary_lines if VAGUE_DESCRIPTORS.search(line)),
        summary_lines[0],
    )
    prefix_match = BULLET_PREFIX.match(original)
    prefix = prefix_match.group(0) if prefix_match else ""
    content = original[len(prefix):].strip()
    base = VAGUE_DESCRIPTORS.sub("", content)
    base = re.sub(r"\s+", " ", base)
    base = re.sub(r"^(?:and|or)\s+", "", base, flags=re.IGNORECASE)
    base = re.sub(r"[,;:]\s*([.!?])", r"\1", base)
    base = base.strip(" ,;:-.")
    source_evidence = _clean_evidence(supporting_lines)[:5]

    if new_skills:
        subject = base or "[Add a role focus supported by the resume]"
        proposed = f"{prefix}{subject} with documented skills in {', '.join(new_skills)}."
        explanation = (
            "Removes broad wording and uses only skills detected in other resume "
            "sections. The existing role wording is retained; no new outcome or "
            "responsibility is claimed."
        )
    elif base:
        proposed = f"{prefix}{base}."
        explanation = (
            "Removes a broad descriptor while preserving the original wording. "
            "No additional factual detail was added because supporting skill "
            "evidence was not found."
        )
    else:
        proposed = (
            "[Add a role focus or strength only if it is explicitly supported "
            "elsewhere in the resume]"
        )
        explanation = (
            "The summary contains broad wording, but no supporting detail was "
            "found elsewhere in the extracted resume. The bracketed text is a "
            "prompt, not a suggested fact."
        )

    return _suggestion(
        "vague_wording",
        "low",
        original,
        proposed,
        explanation,
        source_evidence,
    )


def analyze_resume_improvements(
    extracted_text: str,
    resume_skills: list[dict[str, Any]],
) -> dict[str, Any]:
    parsed = _parse_sections(extracted_text)
    section_results: list[dict[str, Any]] = []
    all_suggestions: list[dict[str, Any]] = []

    for key, title, _ in SECTION_HEADINGS:
        lines = parsed[key]
        section_text = "\n".join(lines)
        found = any(line.strip() for line in lines)
        suggestions: list[dict[str, Any]] = []
        detected: list[str] = []
        for line in lines:
            if not line.strip():
                continue
            line_skills, _ = _skill_evidence(line, resume_skills)
            detected.extend(line_skills)

        if not found:
            suggestions.append(_suggestion(
                "section_presence",
                "info",
                "",
                f"[Add a {title.lower()} section only if relevant information is available]",
                f"No explicit {title.lower()} section was identified in the extracted text. Include it only when you have accurate information to add.",
            ))
        else:
            for line in lines:
                if not line.strip():
                    continue
                suggestions.extend(_analyze_clarity(line, resume_skills))
            if key == "professional_summary":
                summary_suggestion = _summary_suggestion(
                    lines,
                    parsed,
                    resume_skills,
                )
                if summary_suggestion:
                    suggestions.append(summary_suggestion)
            if key in {"projects", "experience_training"}:
                bullets = [line for line in lines if line.strip()]
                starters = [
                    match.group(1).casefold()
                    for line in bullets
                    if (match := ACTION_START.match(line))
                ]
                repeated = {
                    word for word, count in Counter(starters).items()
                    if count > 1
                }
                seen: set[str] = set()
                for line in bullets:
                    suggestions.extend(_analyze_bullet(
                        line,
                        resume_skills,
                        include_completeness_prompts=key != "projects",
                    ))
                    match = ACTION_START.match(line)
                    if match:
                        starter = match.group(1).casefold()
                        if starter in repeated and starter in seen:
                            prefix_match = BULLET_PREFIX.match(line)
                            prefix = prefix_match.group(0) if prefix_match else ""
                            rest = line[len(prefix):].strip()[match.end() - len(prefix):].strip()
                            suggestions.append(_suggestion(
                                "repeated_wording",
                                "low",
                                line,
                                f"{prefix}[Use a distinct action verb only if accurate] {rest}",
                                "The opening verb repeats elsewhere in this section. Vary wording only when the replacement accurately describes the same work.",
                            ))
                        seen.add(starter)
            if key == "projects":
                project_guidance = _project_guidance(lines, resume_skills)
                if project_guidance:
                    suggestions.append(project_guidance)

        section_results.append({
            "key": key,
            "title": title,
            "found": found,
            "original_text": section_text,
            "detected_skills": list(dict.fromkeys(detected)),
            "suggestions": suggestions,
        })
        all_suggestions.extend(suggestions)

    counts = Counter(suggestion["category"] for suggestion in all_suggestions)
    return {
        "summary": {
            "total_suggestions": len(all_suggestions),
            "sections_found": sum(section["found"] for section in section_results),
            "sections_analyzed": len(section_results),
            "category_counts": dict(counts),
            "text": (
                f"Reviewed {sum(section['found'] for section in section_results)} of "
                f"{len(section_results)} supported sections and identified "
                f"{len(all_suggestions)} review suggestions."
            ),
        },
        "sections": section_results,
        "disclaimer": (
            "Suggestions are deterministic writing aids based only on extracted resume text "
            "and detected skill evidence. Bracketed text is a placeholder, not a factual claim. "
            "Verify every change before using it."
        ),
    }
