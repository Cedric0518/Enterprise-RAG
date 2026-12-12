"""Load the chunk vectors of an embedding run into a Pinecone serverless index."""

import argparse
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from pinecone import Pinecone, ServerlessSpec

from enterprise_rag.embeddings import model_name

STEP = 2_000

parser = argparse.ArgumentParser()
parser.add_argument("--subset", default="hard_v2_50k", help="name used in the chunk file")
parser.add_argument("--chunk-size", type=int, default=512, help="token budget of the chunks")
parser.add_argument("--index", default="enterprise-rag", help="Pinecone index name")
parser.add_argument("--replace", action="store_true", help="delete and reload an existing index")
args = parser.parse_args()

model = model_name()
run_dir = Path(f"data/embeddings/{args.subset}_c{args.chunk_size}_{model}")
chunk_file = f"data/processed/chunks_{args.subset}_{args.chunk_size}.parquet"
doc_ids = pd.read_parquet(chunk_file, columns=["doc_id"]).doc_id.tolist()
pattern = "part-[0-9][0-9][0-9][0-9][0-9].npy"
parts = [np.load(p, mmap_mode="r") for p in sorted(run_dir.glob(pattern))]
if sum(len(p) for p in parts) != len(doc_ids):
    raise SystemExit(f"{run_dir} does not hold one vector per chunk")

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
if pc.has_index(args.index):
    if not args.replace:
        raise SystemExit(f"index {args.index} exists; pass --replace to reload it")
    pc.delete_index(args.index)

start = time.time()
pc.create_index(
    name=args.index,
    dimension=parts[0].shape[1],
    metric="cosine",
    spec=ServerlessSpec(cloud="aws", region="us-east-1"),
)
index = pc.Index(args.index)
row = 0
for part in parts:
    for first in range(0, len(part), STEP):
        block = np.asarray(part[first : first + STEP], dtype=np.float32)
        vectors = [
            (str(row + i), vector.tolist(), {"doc_id": doc_ids[row + i]})
            for i, vector in enumerate(block)
        ]
        response = index.upsert(vectors=vectors, batch_size=96, show_progress=False)
        if response.has_errors:
            raise SystemExit(f"upsert failed: {response}")
        row += len(block)
    print(f"{row} vectors sent, {time.time() - start:.0f} s", flush=True)

while index.describe_index_stats().total_vector_count < row:
    time.sleep(5)
print(f"{row} vectors searchable in index {args.index} after {time.time() - start:.0f} s")
