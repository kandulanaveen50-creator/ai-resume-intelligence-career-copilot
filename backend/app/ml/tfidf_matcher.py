import re
from typing import Iterable

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


TOKEN_PATTERN = re.compile(r"(?u)\b[\w+#./-]+\b")
KEYWORD_STOP_WORDS = set(ENGLISH_STOP_WORDS)


def preprocess(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[_]+", " ", text)
    return " ".join(text.split())


def calculate_tfidf_match(resume_text: str, job_text: str) -> dict[str, object]:
    resume_text = preprocess(resume_text)
    job_text = preprocess(job_text)
    if len(resume_text) < 2 or len(job_text) < 5:
        return {
            "score": 0.0,
            "matched_keywords": [],
            "missing_keywords": [],
            "method": "TF-IDF cosine similarity",
        }

    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words=None,
        token_pattern=r"(?u)\b[\w+#./-]+\b",
        ngram_range=(1, 2),
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform([resume_text, job_text])
    score = float(cosine_similarity(matrix[0], matrix[1])[0][0])
    score = round(max(0.0, min(1.0, score)) * 100.0, 2)

    resume_tokens = set(TOKEN_PATTERN.findall(resume_text))
    job_tokens = [
        token
        for token in TOKEN_PATTERN.findall(job_text)
        if len(token) > 1 and token not in KEYWORD_STOP_WORDS
    ]
    unique_job_tokens = list(dict.fromkeys(job_tokens))
    matched = [token for token in unique_job_tokens if token in resume_tokens]
    missing = [token for token in unique_job_tokens if token not in resume_tokens]
    return {
        "score": score,
        "matched_keywords": matched[:50],
        "missing_keywords": missing[:50],
        "method": "TF-IDF cosine similarity",
    }

