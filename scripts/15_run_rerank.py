"""Rerank each dev question's candidates with Cohere Rerank 5 or Jev, and evaluate the new order."""

import argparse
import asyncio
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from enterprise_rag.chunking import ENC, normalize
from enterprise_rag.data import connect, load_split
from enterprise_rag.evaluate import score_run, summarize
from enterprise_rag.rerank import ScoreCache, cohere_scores, jev_scores, order, truncate

load_dotenv()
OUT = Path("evals/results")
CANDIDATES = OUT / "r3_dense_hard_v2_50k_c512_embed-v5.0-pro_dev_run.json"
DEFAULT_MODEL = {
    "cohere": os.environ.get("COHERE_RERANK_MODEL", "rerank-v5.0-pro"),
    "jev": os.environ.get("JEV_MODEL", "jev-latest"),
}
PRICE_PER_MILLION = {"cohere": 0.05, "jev": 0.042}  # Rerank 5 Pro; Jev input tokens

parser = argparse.ArgumentParser()
parser.add_argument("--reranker", choices=["cohere", "jev"], required=True)
parser.add_argument("--model", help="default: COHERE_RERANK_MODEL or JEV_MODEL from .env")
parser.add_argument("--candidates", default=str(CANDIDATES), help="first-stage *_run.json")
parser.add_argument("--name", default="cohere", help="name of the first stage, for file names")
parser.add_argument("--depth", type=int, default=50, help="candidates reranked per question")
parser.add_argument("--max-doc-tokens", type=int, default=4000, help="longer documents are cut")
parser.add_argument("--concurrency", type=int, default=8, help="Jev calls in flight at once")
parser.add_argument("--limit", type=int, help="only the first N questions, to try things out")
parser.add_argument("--step", default="r6", help="plan step, used in the result file names")
parser.add_argument("--split", default="dev", choices=["dev", "test"], help="question split")
args = parser.parse_args()

model = args.model or DEFAULT_MODEL[args.reranker]
questions = load_split(args.split)
if args.limit:
    questions = questions.head(args.limit)
first_stage = json.loads(Path(args.candidates).read_text())
candidates = {qid: first_stage[qid][: args.depth] for qid in questions.question_id}

# The text of every candidate: title, then content, cut to the same budget for both rerankers.
wanted = pd.DataFrame({"doc_id": sorted({d for docs in candidates.values() for d in docs})})
con = connect()
con.register("wanted", wanted)
rows = con.sql(
    "SELECT doc_id, any_value(title) AS title, any_value(content) AS content "
    "FROM docs JOIN wanted USING (doc_id) GROUP BY doc_id"
).df()
texts, cut = {}, 0
for r in rows.itertuples():
    texts[r.doc_id], was_cut = truncate(f"{r.title}\n\n{normalize(r.content)}", args.max_doc_tokens)
    cut += was_cut
print(f"{len(texts)} documents, {cut} cut to {args.max_doc_tokens} tokens")

cache = ScoreCache(Path("data/rerank") / f"{args.reranker}_{model}_t{args.max_doc_tokens}.jsonl")
latencies: list[float] = []


async def main() -> tuple[dict[str, list[str]], int]:
    if args.reranker == "cohere":
        import cohere

        api = cohere.ClientV2(api_key=os.environ["COHERE_API_KEY"], max_retries=10)
    else:
        from typesafe_sdk import AsyncTypeSafeClient

        api = AsyncTypeSafeClient(model=model)
    reranked, scored_tokens = {}, 0
    for i, q in enumerate(questions.itertuples(), start=1):
        docs = candidates[q.question_id]
        missing = cache.missing(q.question_id, docs)
        if missing:
            todo = {doc: texts[doc] for doc in missing}
            start = time.perf_counter()
            if args.reranker == "cohere":
                new = cohere_scores(api, model, q.question, todo)
            else:
                new = await jev_scores(api, q.question, todo, args.concurrency)
            latencies.append((time.perf_counter() - start) * 1000)
            cache.add(q.question_id, new)
            query_tokens = len(ENC.encode(q.question))
            scored_tokens += sum(len(ENC.encode(t)) + query_tokens for t in todo.values())
        reranked[q.question_id] = order(docs, cache.get(q.question_id, docs))
        if i % 25 == 0:
            print(f"{i}/{len(questions)} questions")
    return reranked, scored_tokens


reranked, scored_tokens = asyncio.run(main())

before = summarize(score_run(candidates, questions))
scores = score_run(reranked, questions)
summary = summarize(scores)
print("Before reranking:")
print(before.loc[["ALL"]])
print("After reranking:")
print(summary)

p50, p95 = (round(float(np.percentile(latencies, q)), 1) if latencies else None for q in (50, 95))
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
settings = {
    "step": args.step.upper(),
    "method": "rerank",
    "reranker": args.reranker,
    "model": model,
    "candidates": args.candidates,
    "depth": args.depth,
    "max_doc_tokens": args.max_doc_tokens,
    "documents_cut": cut,
    "concurrency": args.concurrency if args.reranker == "jev" else None,
    "questions_scored_now": len(latencies),
    "latency_ms_per_question_p50": p50,
    "latency_ms_per_question_p95": p95,
    "tokens_scored_now_estimate": scored_tokens,
    "cost_usd_now_estimate": round(scored_tokens / 1e6 * PRICE_PER_MILLION[args.reranker], 2),
    "split": args.split,
    "questions": len(questions),
    "commit": commit.stdout.strip(),
}
print(json.dumps({k: v for k, v in settings.items() if "now" in k or "latency" in k}, indent=2))
if args.limit:
    raise SystemExit("Trial run (--limit): nothing saved in evals/results.")

name = f"{args.step}_rerank_{args.reranker}_{args.name}_top{args.depth}_{args.split}"
OUT.mkdir(parents=True, exist_ok=True)
scores.to_csv(OUT / f"{name}_scores.csv", index=False)
summary.to_csv(OUT / f"{name}_summary.csv")
(OUT / f"{name}_settings.json").write_text(json.dumps(settings, indent=2) + "\n")
(OUT / f"{name}_run.json").write_text(json.dumps(reranked) + "\n")
