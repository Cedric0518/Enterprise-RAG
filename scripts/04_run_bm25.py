"""Search the dev questions with BM25 and save the scores."""

import json
import subprocess
from pathlib import Path

import tantivy

from enterprise_rag.data import load_split
from enterprise_rag.evaluate import score_run, summarize

INDEX = Path("data/indexes/bm25")
OUT = Path("evals/results")
TOP_K = 50

index = tantivy.Index.open(str(INDEX))
searcher = index.searcher()
questions = load_split("dev")

run = {}
for q in questions.itertuples():
    query, _errors = index.parse_query_lenient(q.question, ["title", "content"])
    hits = searcher.search(query, TOP_K).hits
    run[q.question_id] = [searcher.doc(address)["doc_id"][0] for _score, address in hits]

scores = score_run(run, questions)
summary = summarize(scores)
print(summary)

commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
settings = {
    "step": "R1",
    "method": "BM25 (Tantivy)",
    "tokenizer": "en_stem",
    "fields": ["title", "content"],
    "top_k": TOP_K,
    "split": "dev",
    "questions": len(questions),
    "commit": commit.stdout.strip(),
}
OUT.mkdir(parents=True, exist_ok=True)
scores.to_csv(OUT / "r1_bm25_dev_scores.csv", index=False)
summary.to_csv(OUT / "r1_bm25_dev_summary.csv")
(OUT / "r1_bm25_dev_settings.json").write_text(json.dumps(settings, indent=2) + "\n")