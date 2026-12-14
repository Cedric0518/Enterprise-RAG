"""Search the dev questions with BM25 and save the scores."""

import argparse
import json
import subprocess
from pathlib import Path

import tantivy

from enterprise_rag.data import load_split
from enterprise_rag.evaluate import score_run, summarize
from enterprise_rag.metrics import dedupe

OUT = Path("evals/results")
TOP_K = 50

parser = argparse.ArgumentParser()
parser.add_argument("--index", default="bm25", help="folder name under data/indexes")
parser.add_argument("--step", default="r1", help="plan step, used in the result file names")
parser.add_argument("--hits", type=int, default=TOP_K, help="results fetched before deduplication")
parser.add_argument("--split", default="dev", choices=["dev", "test"], help="question split")
args = parser.parse_args()
name = f"{args.step}_{args.index}_{args.split}"

index = tantivy.Index.open(str(Path("data/indexes") / args.index))
searcher = index.searcher()
if searcher.num_docs == 0:
    raise SystemExit(f"index {args.index} is empty, build it first")
questions = load_split(args.split)

run = {}
for q in questions.itertuples():
    query, _errors = index.parse_query_lenient(q.question, ["title", "content"])
    hits = searcher.search(query, args.hits).hits
    run[q.question_id] = [searcher.doc(address)["doc_id"][0] for _score, address in hits]

scores = score_run(run, questions)
summary = summarize(scores)
print(summary)

commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
settings = {
    "step": args.step.upper(),
    "method": "BM25 (Tantivy)",
    "index": args.index,
    "tokenizer": "en_stem",
    "fields": ["title", "content"],
    "top_k": TOP_K,
    "hits": args.hits,
    "split": args.split,
    "questions": len(questions),
    "commit": commit.stdout.strip(),
}
OUT.mkdir(parents=True, exist_ok=True)
scores.to_csv(OUT / f"{name}_scores.csv", index=False)
summary.to_csv(OUT / f"{name}_summary.csv")
(OUT / f"{name}_settings.json").write_text(json.dumps(settings, indent=2) + "\n")

ranking = {qid: dedupe(docs)[:50] for qid, docs in run.items()}
(OUT / f"{name}_run.json").write_text(json.dumps(ranking) + "\n")
