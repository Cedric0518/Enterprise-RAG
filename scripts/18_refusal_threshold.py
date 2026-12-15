"""Set the refusal threshold on dev from the best reranker score, then check it on another split.

Rule, fixed before looking at the scores: refuse when the best Cohere Rerank score of a question is
below the 2nd percentile of the best scores of the dev questions that do have an answer. At most
about 2% of answerable dev questions are refused; the question is how many "info not found"
questions this catches.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from enterprise_rag.data import load_split

OUT = Path("evals/results")
NOT_FOUND = "info_not_found"

parser = argparse.ArgumentParser()
parser.add_argument("--percentile", type=float, default=2.0, help="%% of answerable dev refused")
parser.add_argument("--check", default="test", choices=["dev", "test"], help="split to check on")
args = parser.parse_args()


def best_scores(split: str) -> pd.DataFrame:
    """One row per question: its type, and the best reranker score among its candidates."""
    retrieval = json.loads((OUT / f"g1_retrieval_{split}.json").read_text())
    questions = load_split(split, answerable_only=False)
    best = [retrieval[qid][0][1] for qid in questions.question_id]
    return pd.DataFrame({"question_type": questions.question_type.to_numpy(), "best": best})


dev = best_scores("dev")
if NOT_FOUND not in set(dev.question_type):
    raise SystemExit(f"no '{NOT_FOUND}' question in dev; types: {sorted(set(dev.question_type))}")
threshold = float(np.percentile(dev.best[dev.question_type != NOT_FOUND], args.percentile))
print(f"Threshold: refuse when the best score is below {threshold:.4f}\n")

rows = []
for split in dict.fromkeys(["dev", args.check]):
    scores = best_scores(split)
    not_found = scores.question_type == NOT_FOUND
    refused = scores.best < threshold
    rows.append(
        {
            "split": split,
            "threshold": round(threshold, 4),
            "not_found": int(not_found.sum()),
            "not_found_refused": int((not_found & refused).sum()),
            "answerable": int((~not_found).sum()),
            "answerable_refused": int((~not_found & refused).sum()),
            "median_best_not_found": round(float(scores.best[not_found].median()), 3),
            "median_best_answerable": round(float(scores.best[~not_found].median()), 3),
        }
    )
report = pd.DataFrame(rows)
print(report.to_string(index=False))
report.to_csv(OUT / "g1_refusal_threshold.csv", index=False)
