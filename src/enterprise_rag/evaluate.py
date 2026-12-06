

"""Score a retrieval run against the expected documents."""

from collections.abc import Mapping, Sequence

import pandas as pd

from enterprise_rag.metrics import recall_at_k, reciprocal_rank

KS = (5, 10, 50)


def score_run(run: Mapping[str, Sequence[str]], questions: pd.DataFrame) -> pd.DataFrame:
    """One row per question: recall@k for each k in KS, and reciprocal rank within 10."""
    rows = []
    for q in questions.itertuples():
        ranked = run[q.question_id]
        row = {"question_id": q.question_id, "question_type": q.question_type}
        for k in KS:
            row[f"recall@{k}"] = recall_at_k(ranked, q.expected_doc_ids, k)
        row["rr@10"] = reciprocal_rank(ranked, q.expected_doc_ids, k=10)
        rows.append(row)
    return pd.DataFrame(rows)


def summarize(scores: pd.DataFrame) -> pd.DataFrame:
    """Mean of each metric per question type, plus an ALL row. The mean of rr@10 is MRR@10."""
    metrics = [c for c in scores.columns if c.startswith(("recall@", "rr@"))]
    by_type = scores.groupby("question_type")[metrics].mean()
    by_type["n"] = scores.groupby("question_type").size()
    overall = scores[metrics].mean().to_frame("ALL").T
    overall["n"] = len(scores)
    return pd.concat([by_type, overall]).round(3)