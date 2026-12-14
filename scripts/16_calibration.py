"""Check whether reranker scores are calibrated: share of expected documents per score bucket."""

import argparse
import json
from pathlib import Path

import pandas as pd

from enterprise_rag.data import load_split
from enterprise_rag.rerank import ScoreCache

OUT = Path("evals/results")
CANDIDATES = OUT / "r3_dense_hard_v2_50k_c512_embed-v5.0-pro_dev_run.json"

parser = argparse.ArgumentParser()
parser.add_argument("--caches", nargs="+", required=True, help="data/rerank/*.jsonl score files")
parser.add_argument("--candidates", default=str(CANDIDATES), help="first-stage *_run.json")
parser.add_argument("--depth", type=int, default=50, help="candidates reranked per question")
args = parser.parse_args()

questions = load_split("dev")
first_stage = json.loads(Path(args.candidates).read_text())
rows = []
for path in args.caches:
    cache = ScoreCache(Path(path))
    for q in questions.itertuples():
        expected = set(q.expected_doc_ids)
        for doc in first_stage[q.question_id][: args.depth]:
            score = cache.scores[q.question_id, doc]
            rows.append(
                {
                    "reranker": Path(path).stem,
                    "question_id": q.question_id,
                    "score": score,
                    "expected": doc in expected,
                }
            )
pairs = pd.DataFrame(rows)
pairs["bucket"] = (pairs.score.clip(upper=0.999) * 10).astype(int) / 10

calibration = (
    pairs.groupby(["reranker", "bucket"])
    .agg(documents=("expected", "size"), share_expected=("expected", "mean"))
    .round(3)
)
print(calibration.to_string())

# Can the best score of a question tell whether its answer is among the candidates? (G1 refusal)
best = pairs.groupby(["reranker", "question_id"]).agg(
    best=("score", "max"), found=("expected", "any")
)
separation = best.groupby(["reranker", "found"]).best.median().unstack().round(3)
separation.columns = ["answer_not_in_candidates", "answer_in_candidates"]
print(separation)

calibration.to_csv(OUT / "r6_calibration_dev.csv")
separation.to_csv(OUT / "r6_best_score_dev.csv")
