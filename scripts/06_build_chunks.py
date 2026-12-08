"""Split the documents of a subset, or of the whole corpus, into chunks saved as Parquet."""

import argparse
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from enterprise_rag.chunking import n_tokens, normalize, split_text
from enterprise_rag.data import CORPUS

parser = argparse.ArgumentParser()
parser.add_argument("--subset", default="hard_50k", help="'all' or evals/subsets/<SUBSET>.txt")
parser.add_argument("--max-tokens", type=int, required=True, help="token budget of a chunk")
args = parser.parse_args()

keep = None
if args.subset != "all":
    keep = set(Path(f"evals/subsets/{args.subset}.txt").read_text().split())

out = Path(f"data/processed/chunks_{args.subset}_{args.max_tokens}.parquet")
schema = pa.schema(
    [
        ("uid", pa.string()),
        ("doc_id", pa.string()),
        ("source", pa.string()),
        ("title", pa.string()),
        ("content", pa.string()),
        ("n_tokens", pa.int64()),
    ]
)

start = time.time()
docs, empty, sizes = 0, 0, []
columns = ["uid", "doc_id", "source", "title", "content"]
with pq.ParquetWriter(out, schema, compression="zstd") as writer:
    for batch in pq.ParquetFile(CORPUS).iter_batches(batch_size=20_000, columns=columns):
        rows = []
        for d in batch.to_pylist():
            if keep is not None and d["uid"] not in keep:
                continue
            docs += 1
            pieces = split_text(normalize(d["content"]), args.max_tokens)
            if not pieces:
                empty += 1
            for i, piece in enumerate(pieces):
                size = n_tokens(piece)
                sizes.append(size)
                rows.append({**d, "uid": f"{d['uid']}@{i}", "content": piece, "n_tokens": size})
        if rows:
            writer.write_table(pa.Table.from_pylist(rows, schema=schema))
        print(f"{docs} documents, {len(sizes)} chunks, {time.time() - start:.0f} s", flush=True)

median = sorted(sizes)[len(sizes) // 2]
print(
    f"{docs} documents ({empty} without text) -> {len(sizes)} chunks, "
    f"median {median} tokens, in {time.time() - start:.0f} s -> {out}"
)
