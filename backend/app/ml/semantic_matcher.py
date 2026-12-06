from functools import lru_cache
from typing import Protocol

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


class _EmbeddingModel(Protocol):
    def encode(self, sentences: list[str], convert_to_numpy: bool = True) -> np.ndarray: ...


@lru_cache(maxsize=1)
def _load_model(model_name: str) -> _EmbeddingModel:
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def calculate_semantic_match(
    resume_text: str,
    job_text: str,
    model_name: str = "all-MiniLM-L6-v2",
    enabled: bool = True,
) -> dict[str, object]:
    if not enabled:
        return {
            "score": None,
            "status": "disabled",
            "model_name": model_name,
            "error": "Sentence Transformer matching is disabled by configuration.",
        }
    resume_text = resume_text.strip()
    job_text = job_text.strip()
    if len(resume_text) < 10 or len(job_text) < 10:
        return {
            "score": None,
            "status": "insufficient_text",
            "model_name": model_name,
            "error": "Resume or job description is too short for a reliable semantic embedding.",
        }
    try:
        model = _load_model(model_name)
        embeddings = model.encode([resume_text, job_text], convert_to_numpy=True)
        score = float(cosine_similarity([embeddings[0]], [embeddings[1]])[0][0])
        normalized = round((max(-1.0, min(1.0, score)) + 1.0) * 50.0, 2)
        return {
            "score": normalized,
            "status": "available",
            "model_name": model_name,
            "error": None,
        }
    except Exception as exc:
        return {
            "score": None,
            "status": "unavailable",
            "model_name": model_name,
            "error": f"Sentence Transformer model could not be loaded or used: {type(exc).__name__}.",
        }
