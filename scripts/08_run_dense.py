"""Search the dev questions with dense vectors (exact cosine) and save the scores."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from enterprise_rag.data import load_split
from enterprise_rag.dense import search
from enterprise_rag.embeddings import PROVIDER, client, embed_many, model_name
from enterprise_rag.evaluate import score_run, summarize
from enterprise_rag.metrics import dedupe

OUT = Path("evals/results")

parser = argparse.ArgumentParser()
parser.add_argument("--subset", default="hard_50k", help="name used in the chunk file")
parser.add_argument("--chunk-size", type=int, default=512, help="token budget of the chunks")
parser.add_argument("--step", default="r3", help="plan step, used in the result file names")
parser.add_argument("--hits", type=int, default=200, help="chunks fetched before deduplication")
parser.add_argument("--vectors", help="reuse this run's vectors (e.g. all), keeping --subset docs")
parser.add_argument("--split", default="dev", choices=["dev", "test"], help="question split")
args = parser.parse_args()

model = model_name()
source = args.vectors or args.subset
run_name = f"{source}_c{args.chunk_size}_{model}"
chunk_file = f"data/processed/chunks_{source}_{args.chunk_size}.parquet"
chunks = pd.read_parquet(chunk_file, columns=["uid", "doc_id"])

paths = sorted(Path("data/embeddings", run_name).glob("part-[0-9][0-9][0-9][0-9][0-9].npy"))
parts = [np.load(p, mmap_mode="r") for p in paths]
embedded = sum(len(p) for p in parts)
if embedded != len(chunks):
    raise SystemExit(f"{embedded} of {len(chunks)} chunks embedded, finish 07_embed_chunks.py")

doc_ids = chunks.doc_id.to_numpy()
if args.vectors:
    keep = set(Path(f"evals/subsets/{args.subset}.txt").read_text().split())
    mask = chunks.uid.str.rsplit("@", n=1).str[0].isin(keep).to_numpy()
    starts = np.cumsum([0] + [len(p) for p in parts[:-1]])
    parts = [np.asarray(p[mask[s : s + len(p)]]) for p, s in zip(parts, starts, strict=True)]
    doc_ids = doc_ids[mask]
    run_name = f"{args.subset}_from_{run_name}"
    print(f"{mask.sum()} of {len(mask)} chunks kept for {args.subset}")

questions = load_split(args.split)
query_vectors, _tokens = embed_many(client(), model, questions.question.tolist(), role="query")
rows = search(parts, query_vectors, k=args.hits)
run = {qid: doc_ids[r].tolist() for qid, r in zip(questions.question_id, rows, strict=True)}

scores = score_run(run, questions)
summary = summarize(scores)
print(summary)

commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
settings = {
    "step": args.step.upper(),
    "method": "dense, exact cosine search",
    "provider": PROVIDER,
    "model": model,
    "subset": args.subset,
    "vectors": source,
    "chunk_size": args.chunk_size,
    "chunk_prefix": "title",
    "hits": args.hits,
    "split": args.split,
    "questions": len(questions),
    "commit": commit.stdout.strip(),
}
name = f"{args.step}_dense_{run_name}_{args.split}"
OUT.mkdir(parents=True, exist_ok=True)
scores.to_csv(OUT / f"{name}_scores.csv", index=False)
summary.to_csv(OUT / f"{name}_summary.csv")
(OUT / f"{name}_settings.json").write_text(json.dumps(settings, indent=2) + "\n")

ranking = {qid: dedupe(docs)[:50] for qid, docs in run.items()}
(OUT / f"{name}_run.json").write_text(json.dumps(ranking) + "\n")
