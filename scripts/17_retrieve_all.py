"""Retrieve and rerank the candidates of every question of a split, with or without an answer.

This is the input of answer generation (G1): for each question, the top candidates of Cohere Embed 5
reranked by Cohere Rerank 5, with their scores. Unlike 08 and 15, it keeps the questions that have
no expected document (high level, info not found), which retrieval metrics cannot score.
"""

import argparse
import json
import os
from pathlib import Path

import cohere
import numpy as np
import pandas as pd

from enterprise_rag.data import load_split
from enterprise_rag.dense import search
from enterprise_rag.embeddings import PROVIDER, client, embed_many, model_name
from enterprise_rag.metrics import dedupe
from enterprise_rag.rerank import ScoreCache, candidate_texts, cohere_scores, order

OUT = Path("evals/results")

parser = argparse.ArgumentParser()
parser.add_argument("--split", required=True, choices=["dev", "test"], help="question split")
parser.add_argument("--subset", default="hard_v2_50k", help="name used in the chunk file")
parser.add_argument("--chunk-size", type=int, default=512, help="token budget of the chunks")
parser.add_argument("--hits", type=int, default=200, help="chunks fetched before deduplication")
parser.add_argument("--depth", type=int, default=50, help="candidates reranked per question")
parser.add_argument("--max-doc-tokens", type=int, default=4000, help="longer documents are cut")
parser.add_argument(
    "--rerank-model", default=os.environ.get("COHERE_RERANK_MODEL", "rerank-v5.0-pro")
)
args = parser.parse_args()

if PROVIDER != "cohere":
    raise SystemExit("run with EMBED_PROVIDER=cohere: the stored vectors are Cohere Embed 5")
model = model_name()
questions = load_split(args.split, answerable_only=False)

# First stage: exact search over the stored chunk vectors, as in 08_run_dense.py.
chunk_file = f"data/processed/chunks_{args.subset}_{args.chunk_size}.parquet"
doc_ids = pd.read_parquet(chunk_file, columns=["doc_id"]).doc_id.to_numpy()
run_dir = Path("data/embeddings") / f"{args.subset}_c{args.chunk_size}_{model}"
pattern = "part-[0-9][0-9][0-9][0-9][0-9].npy"
parts = [np.load(p, mmap_mode="r") for p in sorted(run_dir.glob(pattern))]
if sum(len(p) for p in parts) != len(doc_ids):
    raise SystemExit(f"the vectors in {run_dir} do not match {chunk_file}")
vectors, _tokens = embed_many(client(), model, questions.question.tolist(), role="query")
rows = search(parts, vectors, k=args.hits)
candidates = {
    qid: dedupe(doc_ids[r].tolist())[: args.depth]
    for qid, r in zip(questions.question_id, rows, strict=True)
}

# Second stage: Cohere Rerank 5, reusing every score already paid for in R6.
texts, cut = candidate_texts(candidates.values(), args.max_doc_tokens)
cache = ScoreCache(Path("data/rerank") / f"cohere_{args.rerank_model}_t{args.max_doc_tokens}.jsonl")
api = cohere.ClientV2(api_key=os.environ["COHERE_API_KEY"], max_retries=10)
paid = 0
for q in questions.itertuples():
    missing = cache.missing(q.question_id, candidates[q.question_id])
    if missing:
        todo = {doc: texts[doc] for doc in missing}
        cache.add(q.question_id, cohere_scores(api, args.rerank_model, q.question, todo))
        paid += 1

retrieval = {}
for q in questions.itertuples():
    docs = candidates[q.question_id]
    scores = cache.get(q.question_id, docs)
    retrieval[q.question_id] = [[doc, scores[doc]] for doc in order(docs, scores)]

print(f"{len(questions)} questions; {paid} reranked now, the others from the cache; {cut} cut")
print(questions.question_type.value_counts().to_string())
OUT.mkdir(parents=True, exist_ok=True)
(OUT / f"g1_retrieval_{args.split}.json").write_text(json.dumps(retrieval) + "\n")
