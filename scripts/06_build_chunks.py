"""Split the documents of a subset into chunks and save them as Parquet."""

import argparse
import time
from pathlib import Path

import pandas as pd

from enterprise_rag.chunking import n_tokens, normalize, split_text
from enterprise_rag.data import connect

parser = argparse.ArgumentParser()
parser.add_argument("--subset", default="hard_50k", help="uids in evals/subsets/<SUBSET>.txt")
parser.add_argument("--max-tokens", type=int, required=True, help="token budget of a chunk")
args = parser.parse_args()

uids = Path(f"evals/subsets/{args.subset}.txt").read_text().split()
docs = (
    connect()
    .execute(
        "SELECT uid, doc_id, source, title, content FROM docs WHERE uid IN (SELECT unnest(?))",
        [uids],
    )
    .df()
)

start = time.time()
rows = []
empty = 0
for d in docs.itertuples():
    chunks = split_text(normalize(d.content), args.max_tokens)
    if not chunks:
        empty += 1
    for i, chunk in enumerate(chunks):
        rows.append(
            {
                "uid": f"{d.uid}@{i}",
                "doc_id": d.doc_id,
                "source": d.source,
                "title": d.title,
                "content": chunk,
                "n_tokens": n_tokens(chunk),
            }
        )

chunks = pd.DataFrame(rows)
out = Path(f"data/processed/chunks_{args.subset}_{args.max_tokens}.parquet")
chunks.to_parquet(out, compression="zstd", index=False)
print(
    f"{len(docs)} documents ({empty} without text) -> {len(chunks)} chunks, "
    f"median {chunks.n_tokens.median():.0f} tokens, in {time.time() - start:.0f} s -> {out}"
)
