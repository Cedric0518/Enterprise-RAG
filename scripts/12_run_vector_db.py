"""Search the dev questions in a vector database, and compare it with exact search."""

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

from enterprise_rag.data import load_split
from enterprise_rag.dense import search
from enterprise_rag.embeddings import client, embed_many, model_name
from enterprise_rag.evaluate import score_run, summarize
from enterprise_rag.metrics import dedupe

OUT = Path("evals/results")

parser = argparse.ArgumentParser()
parser.add_argument("--db", choices=["pgvector", "pinecone"], required=True, help="database")
parser.add_argument("--subset", default="hard_v2_50k", help="name used in the chunk file")
parser.add_argument("--chunk-size", type=int, default=512, help="token budget of the chunks")
parser.add_argument("--hits", type=int, default=200, help="chunks fetched before deduplication")
parser.add_argument("--ef-search", type=int, default=400, help="pgvector: search-time candidates")
parser.add_argument("--index", default="enterprise-rag", help="pinecone: index name")
parser.add_argument("--step", default="r4", help="plan step, used in the result file names")
args = parser.parse_args()

model = model_name()
run_dir = Path(f"data/embeddings/{args.subset}_c{args.chunk_size}_{model}")
chunk_file = f"data/processed/chunks_{args.subset}_{args.chunk_size}.parquet"
doc_ids = pd.read_parquet(chunk_file, columns=["doc_id"]).doc_id.to_numpy()
pattern = "part-[0-9][0-9][0-9][0-9][0-9].npy"
parts = [np.load(p, mmap_mode="r") for p in sorted(run_dir.glob(pattern))]

questions = load_split("dev")
query_vectors, _tokens = embed_many(client(), model, questions.question.tolist(), role="query")
exact = search(parts, query_vectors, k=args.hits)

if args.db == "pgvector":
    import psycopg
    from pgvector import HalfVector
    from pgvector.psycopg import register_vector

    con = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)
    register_vector(con)
    con.execute(f"SET hnsw.ef_search = {args.ef_search}")
    sql = "SELECT id FROM chunks ORDER BY embedding <=> %s LIMIT %s"

    def query(vector: np.ndarray) -> list[int]:
        rows = con.execute(sql, (HalfVector(vector), args.hits)).fetchall()
        return [row[0] for row in rows]

elif args.db == "pinecone":
    from pinecone import Pinecone

    index = Pinecone(api_key=os.environ["PINECONE_API_KEY"]).Index(args.index)
    read_units = []

    def query(vector: np.ndarray) -> list[int]:
        response = index.query(vector=vector.tolist(), top_k=args.hits)
        if response.usage is not None:
            read_units.append(response.usage.read_units)
        return [int(match.id) for match in response.matches]


query(query_vectors[0])  # warm-up: the first query also loads the index into memory
found, latencies = [], []
for vector in query_vectors:
    start = time.perf_counter()
    found.append(query(vector))
    latencies.append(time.perf_counter() - start)

overlap = np.mean([len(set(f) & set(e)) / len(e) for f, e in zip(found, exact, strict=True)])
p50, p95 = np.percentile(latencies, [50, 95]) * 1000
fewest = min(len(f) for f in found)
run = {qid: doc_ids[f].tolist() for qid, f in zip(questions.question_id, found, strict=True)}
scores = score_run(run, questions)
summary = summarize(scores)
print(summary)
print(f"overlap with exact top {args.hits}: {overlap:.3f}; fewest results returned: {fewest}")
print(f"latency per query: median {p50:.1f} ms, 95th percentile {p95:.1f} ms")
if args.db == "pinecone":
    print(f"read units: {sum(read_units)} for {len(read_units)} queries")

commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
settings = {
    "step": args.step.upper(),
    "db": args.db,
    "model": model,
    "subset": args.subset,
    "chunk_size": args.chunk_size,
    "hits": args.hits,
    "ef_search": args.ef_search if args.db == "pgvector" else None,
    "overlap_with_exact": round(float(overlap), 4),
    "latency_ms_p50": round(float(p50), 1),
    "latency_ms_p95": round(float(p95), 1),
    "split": "dev",
    "questions": len(questions),
    "commit": commit.stdout.strip(),
}
tuning = f"_ef{args.ef_search}" if args.db == "pgvector" else ""
name = f"{args.step}_{args.db}{tuning}_{args.subset}_c{args.chunk_size}_{model}_dev"
OUT.mkdir(parents=True, exist_ok=True)
scores.to_csv(OUT / f"{name}_scores.csv", index=False)
summary.to_csv(OUT / f"{name}_summary.csv")
(OUT / f"{name}_settings.json").write_text(json.dumps(settings, indent=2) + "\n")
ranking = {qid: dedupe(docs)[:50] for qid, docs in run.items()}
(OUT / f"{name}_run.json").write_text(json.dumps(ranking) + "\n")
