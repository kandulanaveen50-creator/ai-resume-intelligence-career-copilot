# Job Matching Evaluation Report

This report contains results from the actual local evaluation code.
Labels are manually created test annotations, not ground-truth hiring outcomes.

Dataset: 20 resume/job-description pairs
TF-IDF relevance threshold: >= 50.0
Sentence Transformer relevance threshold: >= 65.0

## TF-IDF

- Precision: 0.0
- Recall: 0.0
- F1: 0.0
- Accuracy: 0.4
- Ranking reciprocal rank: 1.0000

## Sentence Transformer

- Model: all-MiniLM-L6-v2
- Precision: 0.75
- Recall: 1.0
- F1: 0.8571
- Accuracy: 0.8
- Ranking reciprocal rank: 1.0

## Limitations

- The dataset is small and manually labelled.
- Labels measure apparent technical relevance, not candidate suitability or hiring outcomes.
- Score thresholds are project test thresholds, not validated hiring thresholds.
- Sentence Transformer first-run execution may require a model download.
