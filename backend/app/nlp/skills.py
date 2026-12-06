import re
from dataclasses import dataclass
from functools import lru_cache

from app.nlp.skill_taxonomy import SKILL_TAXONOMY, SkillDefinition

MAX_EVIDENCE_PER_SKILL = 10
SKILL_SECTION_HEADING_PATTERN = re.compile(
    r"^\s*(?:technical\s+)?(?:skills?|programming\s+languages?|languages?|"
    r"web\s+technologies|technologies|tech(?:nical)?\s+stack|tools)\b"
    r"(?:\s*[:\-]\s*.*)?\s*$",
    re.IGNORECASE,
)
SKILL_SECTION_TITLE_PATTERN = re.compile(
    r"^\s*(?:technical\s+)?(?:skills?|programming\s+languages?|languages?|"
    r"web\s+technologies|technologies|tech(?:nical)?\s+stack|tools)\s*[:\-]?\s*$",
    re.IGNORECASE,
)
DATABASE_SECTION_PATTERN = re.compile(
    r"^\s*databases?\s*(?:[:\-]\s*.*)?$",
    re.IGNORECASE,
)
EVIDENCE_SECTION_TITLE_PATTERN = re.compile(
    r"^\s*(?:technical\s+)?(?:skills?|programming\s+languages?|languages?|"
    r"web\s+technologies|technologies|tech(?:nical)?\s+stack|tools|databases?|"
    r"ai\s*/\s*ml|concepts|projects?|experience|education)\s*[:\-]?\s*$",
    re.IGNORECASE,
)
SHORT_TERM_CONTEXT: dict[str, tuple[re.Pattern[str], re.Pattern[str]]] = {
    "C": (
        re.compile(
            r"\b(?:programming|language|experience|experienced|proficient|proficiency|"
            r"using|with|in)\s+(?:in\s+|with\s+)?$",
            re.IGNORECASE,
        ),
        re.compile(
            r"^\s*(?:programming|language|developer|engineer|programmer|proficient)\b",
            re.IGNORECASE,
        ),
    ),
    "R": (
        re.compile(
            r"\b(?:programming|language|experience|experienced|proficient|proficiency|"
            r"using|with|in)\s+(?:in\s+|with\s+)?$",
            re.IGNORECASE,
        ),
        re.compile(
            r"^\s*(?:programming|language|developer|engineer|programmer|proficient)\b",
            re.IGNORECASE,
        ),
    ),
    "Go": (
        re.compile(
            r"\b(?:programming|language|experience|experienced|proficient|proficiency|"
            r"using|with|in)\s+(?:in\s+|with\s+)?$",
            re.IGNORECASE,
        ),
        re.compile(
            r"^\s*(?:programming|language|developer|engineer|programmer|proficient|backend)\b",
            re.IGNORECASE,
        ),
    ),
    "SQL": (
        re.compile(
            r"\b(?:query|queries|database|server|statement|proficiency|proficient|"
            r"experience|experienced|structured\s+query|write|writing|using|with|in|of)\s+"
            r"(?:in\s+|with\s+)?$",
            re.IGNORECASE,
        ),
        re.compile(
            r"^\s*(?:query|queries|database|server|statement)\b",
            re.IGNORECASE,
        ),
    ),
}


@dataclass(frozen=True)
class SkillMatch:
    name: str
    category: str
    aliases: list[str]
    occurrences: int
    evidence: list[str]


def _alias_pattern(alias: str) -> re.Pattern[str]:
    phrase = r"\s+".join(re.escape(part) for part in alias.split())
    return re.compile(rf"(?<![A-Za-z0-9_]){phrase}(?![A-Za-z0-9_])", re.IGNORECASE)


@lru_cache(maxsize=1)
def _patterns() -> tuple[tuple[SkillDefinition, tuple[tuple[str, re.Pattern[str]], ...]], ...]:
    return tuple(
        (
            skill,
            tuple(
                (alias, _alias_pattern(alias))
                for alias in (skill.name, *skill.aliases)
            ),
        )
        for skill in SKILL_TAXONOMY
    )


def _line_for_span(text: str, start: int, end: int) -> str:
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    if line_end == -1:
        line_end = len(text)
    return text[line_start:line_end].strip()


def _strip_leading_artifacts(line: str) -> str:
    return line.lstrip(" \t\u2022\u00b7\u25aa\u25cf\uFFFD").strip()


def _preceding_section_heading(text: str, line_start: int) -> str | None:
    previous_line_end = line_start
    while previous_line_end > 0:
        previous_line_end -= 1
        if text[previous_line_end] != "\n":
            continue
        previous_line_start = text.rfind("\n", 0, previous_line_end) + 1
        previous_line = _strip_leading_artifacts(
            text[previous_line_start:previous_line_end]
        )
        if previous_line:
            return (
                previous_line
                if EVIDENCE_SECTION_TITLE_PATTERN.fullmatch(previous_line)
                else None
            )
    return None


def _has_short_term_context(
    name: str,
    text: str,
    start: int,
    end: int,
    line: str,
) -> bool:
    if name == "C" and text[end : end + 1] in {"+", "#"}:
        return False
    if name == "C" and ("C++" in line or "C#" in line):
        return True
    if name == "SQL" and re.search(r"\b(?:NoSQL|PostgreSQL|MySQL)\b", line, re.IGNORECASE):
        return True
    line_start = text.rfind("\n", 0, start) + 1
    previous_line = ""
    if line_start:
        previous_line_end = line_start - 1
        previous_line_start = text.rfind("\n", 0, previous_line_end) + 1
        previous_line = _strip_leading_artifacts(
            text[previous_line_start:previous_line_end]
        )
    line_context = _strip_leading_artifacts(line)
    if (
        SKILL_SECTION_HEADING_PATTERN.fullmatch(line_context)
        or SKILL_SECTION_TITLE_PATTERN.fullmatch(previous_line)
    ):
        return True
    if name == "SQL" and (
        DATABASE_SECTION_PATTERN.fullmatch(line_context)
        or DATABASE_SECTION_PATTERN.fullmatch(previous_line)
    ):
        return True
    match_start = start - line_start
    before = line[max(match_start - 45, 0) : match_start]
    after = line[match_start + end - start : match_start + end - start + 45]
    before_pattern, after_pattern = SHORT_TERM_CONTEXT[name]
    return bool(
        before_pattern.search(before)
        or after_pattern.search(after)
    )


def _evidence_for_span(text: str, start: int, end: int) -> str:
    line = _line_for_span(text, start, end)
    if len(line) <= 180:
        snippet = line
    else:
        line_start = text.rfind("\n", 0, start) + 1
        match_start = start - line_start
        snippet_start = max(0, match_start - 70)
        snippet_end = min(len(line), match_start + (end - start) + 70)
        prefix = "…" if snippet_start else ""
        suffix = "…" if snippet_end < len(line) else ""
        snippet = f"{prefix}{line[snippet_start:snippet_end].strip()}{suffix}"

    line_start = text.rfind("\n", 0, start) + 1
    cleaned_line = _strip_leading_artifacts(line)
    section = ""
    if ":" in cleaned_line:
        label = cleaned_line.split(":", maxsplit=1)[0].strip()
        if len(label) <= 60:
            section = label
    if not section:
        section = _preceding_section_heading(text, line_start) or ""
    if section and section.casefold() not in snippet.casefold():
        return f"{section}: {snippet}"
    return snippet


def extract_skills(text: str) -> list[SkillMatch]:
    matches: list[SkillMatch] = []
    for skill, alias_patterns in _patterns():
        candidates: list[tuple[int, int, str, str]] = []
        for alias, pattern in alias_patterns:
            for match in pattern.finditer(text):
                line = _line_for_span(text, match.start(), match.end())
                if (
                    skill.name == "SQL"
                    and re.match(r"\s+injection\b", text[match.end() :], re.IGNORECASE)
                ):
                    continue
                if (
                    skill.name in SHORT_TERM_CONTEXT
                    and alias.casefold() == skill.name.casefold()
                    and not _has_short_term_context(
                        skill.name,
                        text,
                        match.start(),
                        match.end(),
                        line,
                    )
                ):
                    continue
                candidates.append((match.start(), match.end(), alias, match.group()))

        selected: list[tuple[int, int, str, str]] = []
        for candidate in sorted(candidates, key=lambda item: (item[0], -(item[1] - item[0]))):
            if any(
                candidate[0] < existing[1] and existing[0] < candidate[1]
                for existing in selected
            ):
                continue
            selected.append(candidate)

        if not selected:
            continue

        aliases = sorted(
            {
                alias
                for _, _, alias, _ in selected
                if alias.casefold() != skill.name.casefold()
            },
            key=str.casefold,
        )
        evidence = list(
            dict.fromkeys(
                _evidence_for_span(text, start, end)
                for start, end, _, _ in selected
            )
        )[:MAX_EVIDENCE_PER_SKILL]
        matches.append(
            SkillMatch(
                name=skill.name,
                category=skill.category,
                aliases=aliases,
                occurrences=len(selected),
                evidence=evidence,
            )
        )
    return matches
