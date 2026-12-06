import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ml.semantic_matcher import calculate_semantic_match
from app.ml.tfidf_matcher import calculate_tfidf_match

TFIDF_THRESHOLD = 50.0
SEMANTIC_THRESHOLD = 65.0


def classification_metrics(y_true: list[int], y_pred: list[int]) -> dict[str, float]:
    tp = sum(t == 1 and p == 1 for t, p in zip(y_true, y_pred))
    fp = sum(t == 0 and p == 1 for t, p in zip(y_true, y_pred))
    fn = sum(t == 1 and p == 0 for t, p in zip(y_true, y_pred))
    tn = sum(t == 0 and p == 0 for t, p in zip(y_true, y_pred))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(y_true) if y_true else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "accuracy": round(accuracy, 4),
    }


def reciprocal_rank(rows: list[dict[str, Any]], score_key: str) -> float:
    for index, row in enumerate(sorted(rows, key=lambda item: item[score_key], reverse=True), start=1):
        if row["relevance_label"] == 1:
            return 1.0 / index
    return 0.0


def main() -> None:
    root = Path(__file__).resolve().parent
    pairs = json.loads((root / "job_matching_pairs.json").read_text(encoding="utf-8"))
    tfidf_rows: list[dict[str, Any]] = []
    semantic_rows: list[dict[str, Any]] = []
    semantic_status = "not_evaluated"

    for pair in pairs:
        tfidf = calculate_tfidf_match(pair["resume_text"], pair["job_description"])
        tfidf_rows.append({
            "id": pair["id"],
            "relevance_label": pair["relevance_label"],
            "score": tfidf["score"],
        })
        semantic = calculate_semantic_match(pair["resume_text"], pair["job_description"])
        if semantic["status"] == "available":
            semantic_status = "available"
            semantic_rows.append({
                "id": pair["id"],
                "relevance_label": pair["relevance_label"],
                "score": semantic["score"],
            })

    y_true = [row["relevance_label"] for row in tfidf_rows]
    tfidf_pred = [1 if row["score"] >= TFIDF_THRESHOLD else 0 for row in tfidf_rows]
    tfidf_metrics = classification_metrics(y_true, tfidf_pred)

    semantic_metrics = None
    semantic_mrr = None
    if semantic_rows:
        semantic_true = [row["relevance_label"] for row in semantic_rows]
        semantic_pred = [1 if row["score"] >= SEMANTIC_THRESHOLD else 0 for row in semantic_rows]
        semantic_metrics = classification_metrics(semantic_true, semantic_pred)
        semantic_mrr = round(reciprocal_rank(semantic_rows, "score"), 4)

    report = [
        "# Job Matching Evaluation Report",
        "",
        "This report contains results from the actual local evaluation code.",
        "Labels are manually created test annotations, not ground-truth hiring outcomes.",
        "",
        f"Dataset: {len(pairs)} resume/job-description pairs",
        f"TF-IDF relevance threshold: >= {TFIDF_THRESHOLD:.1f}",
        f"Sentence Transformer relevance threshold: >= {SEMANTIC_THRESHOLD:.1f}",
        "",
        "## TF-IDF",
        "",
        f"- Precision: {tfidf_metrics['precision']}",
        f"- Recall: {tfidf_metrics['recall']}",
        f"- F1: {tfidf_metrics['f1']}",
        f"- Accuracy: {tfidf_metrics['accuracy']}",
        f"- Ranking reciprocal rank: {reciprocal_rank(tfidf_rows, 'score'):.4f}",
        "",
        "## Sentence Transformer",
        "",
    ]
    if semantic_metrics:
        report.extend([
            "- Model: all-MiniLM-L6-v2",
            f"- Precision: {semantic_metrics['precision']}",
            f"- Recall: {semantic_metrics['recall']}",
            f"- F1: {semantic_metrics['f1']}",
            f"- Accuracy: {semantic_metrics['accuracy']}",
            f"- Ranking reciprocal rank: {semantic_mrr}",
        ])
    else:
        report.append("- Metrics unavailable: the model could not be loaded in this environment.")

    report.extend([
        "",
        "## Limitations",
        "",
        "- The dataset is small and manually labelled.",
        "- Labels measure apparent technical relevance, not candidate suitability or hiring outcomes.",
        "- Score thresholds are project test thresholds, not validated hiring thresholds.",
        "- Sentence Transformer first-run execution may require a model download.",
    ])
    (root.parent.parent / "docs" / "EVALUATION_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(json.dumps({
        "tfidf": tfidf_metrics,
        "semantic_status": semantic_status,
        "semantic": semantic_metrics,
    }, indent=2))


if __name__ == "__main__":
    main()
