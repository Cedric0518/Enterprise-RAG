"""Build retrieval subsets whose hard negatives come from BM25 and from a dense model."""

import argparse
import os
import random
from pathlib import Path

import numpy as np
import pandas as pd
import tantivy

from enterprise_rag.data import connect, load_questions
from enterprise_rag.dense import search
from enterprise_rag.embeddings import client, embed
from enterprise_rag.metrics import dedupe

NEGATIVES_PER_QUESTION = 50
CHUNK_HITS = 400
SEED = 42
SIZES = (50_000, 100_000)
OUT = Path("evals/subsets")

parser = argparse.ArgumentParser()
parser.add_argument("--chunk-size", type=int, default=512, help="chunks of the full-corpus run")
parser.add_argument("--only-negatives", action="store_true", help="write negatives, keep subsets")
args = parser.parse_args()

deployment = os.environ["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"]
con = connect()
all_uids = [uid for (uid,) in con.execute("SELECT uid FROM docs ORDER BY uid").fetchall()]
questions = load_questions()

# 1. Every version of every expected document, for all 500 questions.
expected_doc_ids = {d for ids in questions.expected_doc_ids for d in ids}
gold = {
    uid
    for (uid,) in con.execute(
        "SELECT uid FROM docs WHERE doc_id IN (SELECT unnest(?))", [list(expected_doc_ids)]
    ).fetchall()
}

# 2. BM25 negatives, exactly as in 05_build_subsets.py.
index = tantivy.Index.open("data/indexes/bm25")
searcher = index.searcher()
bm25 = set()
for question in questions.question:
    query, _errors = index.parse_query_lenient(question, ["title", "content"])
    for _score, address in searcher.search(query, NEGATIVES_PER_QUESTION).hits:
        bm25.add(searcher.doc(address)["uid"][0])
bm25 -= gold

# 3. Dense negatives: the first 50 distinct documents the dense model finds on the full corpus.
chunk_file = f"data/processed/chunks_all_{args.chunk_size}.parquet"
chunk_docs = pd.read_parquet(chunk_file, columns=["uid"]).uid.str.rsplit("@", n=1).str[0]
chunk_docs = chunk_docs.to_numpy()
run_dir = Path(f"data/embeddings/all_c{args.chunk_size}_{deployment}")
pattern = "part-[0-9][0-9][0-9][0-9][0-9].npy"
parts = [np.load(p, mmap_mode="r") for p in sorted(run_dir.glob(pattern))]
if sum(len(p) for p in parts) != len(chunk_docs):
    raise SystemExit("the full-corpus embeddings are incomplete, finish 07_embed_chunks.py")
vectors, _tokens = embed(client(), deployment, questions.question.tolist())
dense = set()
for rows in search(parts, vectors, k=CHUNK_HITS):
    dense.update(dedupe(chunk_docs[rows].tolist())[:NEGATIVES_PER_QUESTION])
dense -= gold

# 4. Save both lists of negatives, so that later runs can tell where their errors come from.
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "negatives_bm25.txt").write_text("\n".join(sorted(bm25)) + "\n")
(OUT / f"negatives_dense_{deployment}.txt").write_text("\n".join(sorted(dense)) + "\n")
if args.only_negatives:
    kept = set((OUT / "hard_v2_50k.txt").read_text().split())
    missing = len((bm25 | dense) - kept)
    print(f"BM25 {len(bm25)}, dense {len(dense)}, missing from hard_v2_50k: {missing}")
    raise SystemExit

# 5. Fill with random documents; the smaller subset is included in the larger one.
negatives = bm25 | dense
rest = sorted(set(all_uids) - gold - negatives)
random.Random(SEED).shuffle(rest)
for size in SIZES:
    fill = size - len(gold) - len(negatives)
    if fill < 0:
        raise SystemExit(f"{len(gold) + len(negatives)} gold and negatives do not fit in {size}")
    subset = gold | negatives | set(rest[:fill])
    (OUT / f"hard_v2_{size // 1000}k.txt").write_text("\n".join(sorted(subset)) + "\n")
print(
    f"gold {len(gold)}, BM25 negatives {len(bm25)}, dense negatives {len(dense)}, "
    f"both {len(bm25 & dense)}, union {len(negatives)}; subsets written to {OUT}"
)
