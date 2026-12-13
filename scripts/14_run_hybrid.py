"""Fuse saved rankings (reciprocal rank fusion) and evaluate the result like any other run."""

import argparse
import json
import subprocess
from pathlib import Path

from enterprise_rag.data import load_split
from enterprise_rag.evaluate import score_run, summarize
from enterprise_rag.fusion import rrf

OUT = Path("evals/results")

parser = argparse.ArgumentParser()
parser.add_argument("--runs", nargs="+", required=True, help="*_run.json files to fuse")
parser.add_argument("--weights", nargs="+", type=float, help="one weight per run (default: 1)")
parser.add_argument("--k", type=int, default=60, help="RRF constant: larger flattens rank gaps")
parser.add_argument("--name", required=True, help="name of the fused method, e.g. bm25_cohere")
parser.add_argument("--step", default="r5", help="plan step, used in the result file names")
args = parser.parse_args()

runs = [json.loads(Path(path).read_text()) for path in args.runs]
questions = load_split("dev")
fused = {
    qid: rrf([run[qid] for run in runs], k=args.k, weights=args.weights)[:50]
    for qid in questions.question_id
}

scores = score_run(fused, questions)
summary = summarize(scores)
print(summary)

commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
settings = {
    "step": args.step.upper(),
    "method": "reciprocal rank fusion",
    "runs": args.runs,
    "weights": args.weights or [1.0] * len(runs),
    "k": args.k,
    "split": "dev",
    "questions": len(questions),
    "commit": commit.stdout.strip(),
}
name = f"{args.step}_hybrid_{args.name}_k{args.k}_dev"
OUT.mkdir(parents=True, exist_ok=True)
scores.to_csv(OUT / f"{name}_scores.csv", index=False)
summary.to_csv(OUT / f"{name}_summary.csv")
(OUT / f"{name}_settings.json").write_text(json.dumps(settings, indent=2) + "\n")
(OUT / f"{name}_run.json").write_text(json.dumps(fused) + "\n")
