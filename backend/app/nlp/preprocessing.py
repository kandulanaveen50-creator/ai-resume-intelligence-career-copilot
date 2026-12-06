import re
import unicodedata
from dataclasses import dataclass

TOKEN_PATTERN = re.compile(
    r"\.NET|C\+\+|C#|Node\.js|CI/CD|Scikit-learn|"
    r"[A-Za-z0-9]+(?:[.+/#-][A-Za-z0-9+#-]+)*",
    re.IGNORECASE,
)

STOP_WORDS = frozenset(
    "a an and are as at be by for from in is of on or the to with".split()
)
PRESERVED_TECHNICAL_TOKENS = frozenset(
    {".net", "c++", "c#", "node.js", "ci/cd", "sql", "aws", "scikit-learn"}
)


@dataclass(frozen=True)
class PreprocessedText:
    original_text: str
    cleaned_text: str
    matching_text: str
    tokens: list[str]
    tokens_without_stop_words: list[str]


def tokenize(text: str, *, remove_stop_words: bool = False) -> list[str]:
    tokens = TOKEN_PATTERN.findall(text)
    if not remove_stop_words:
        return tokens
    return [
        token
        for token in tokens
        if token.casefold() not in STOP_WORDS
        or token.casefold() in PRESERVED_TECHNICAL_TOKENS
    ]


def preprocess_text(text: str) -> PreprocessedText:
    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\t", " ").replace("\x0c", "\n")
    normalized = "".join(
        character
        for character in normalized
        if character == "\n"
        or unicodedata.category(character) not in {"Cc", "Cf"}
    )
    lines = [re.sub(r"[^\S\n]+", " ", line).strip() for line in normalized.split("\n")]
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    tokens = tokenize(cleaned)
    return PreprocessedText(
        original_text=text,
        cleaned_text=cleaned,
        matching_text=cleaned.casefold(),
        tokens=tokens,
        tokens_without_stop_words=tokenize(cleaned, remove_stop_words=True),
    )
