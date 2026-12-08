"""Embed the chunks of a subset with an Azure OpenAI deployment, in resumable shards."""

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from enterprise_rag.embeddings import PRICE_PER_MILLION, batches, client, embed

SHARD = 10_000

parser = argparse.ArgumentParser()
parser.add_argument("--subset", default="hard_50k", help="name used in the chunk file")
parser.add_argument("--chunk-size", type=int, default=512, help="token budget of the chunks")
parser.add_argument("--shards", type=int, help="stop after this many new shards")
parser.add_argument("--dry-run", action="store_true", help="estimate the cost, call nothing")
args = parser.parse_args()

deployment = os.environ["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"]
price = PRICE_PER_MILLION[deployment]
chunks = pd.read_parquet(
    f"data/processed/chunks_{args.subset}_{args.chunk_size}.parquet",
    columns=["title", "content", "n_tokens"],
)
texts = (chunks.title.fillna("") + "\n\n" + chunks.content).tolist()
sizes = chunks.n_tokens.tolist()
n_shards = -(-len(texts) // SHARD)
millions = sum(sizes) / 1e6
print(f"{len(texts)} chunks, {n_shards} shards, ~{millions:.1f} M tokens, ~${millions * price:.2f}")
if args.dry_run:
    raise SystemExit

out = Path(f"data/embeddings/{args.subset}_c{args.chunk_size}_{deployment}")
out.mkdir(parents=True, exist_ok=True)
api = client()
done = 0
for first in range(0, len(texts), SHARD):
    path = out / f"part-{first // SHARD:05d}.npy"
    if path.exists():
        continue
    if args.shards is not None and done == args.shards:
        break
    start = time.time()
    last = min(first + SHARD, len(texts))
    parts, tokens = [], 0
    for a, b in batches(sizes[first:last]):
        vectors, billed = embed(api, deployment, texts[first + a : first + b])
        parts.append(vectors)
        tokens += billed
    tmp = out / f"{path.stem}.tmp.npy"
    np.save(tmp, np.vstack(parts).astype(np.float16))
    tmp.rename(path)
    seconds = round(time.time() - start)
    record = {"part": path.name, "chunks": last - first, "tokens": tokens, "seconds": seconds}
    with open(out / "usage.jsonl", "a") as f:
        f.write(json.dumps(record) + "\n")
    done += 1
    print(f"{path.name}: {last - first} chunks, {tokens} tokens, {seconds} s")

usage_file = out / "usage.jsonl"
if usage_file.exists():
    usage = [json.loads(line) for line in usage_file.read_text().splitlines()]
    billed = sum(u["tokens"] for u in usage)
    cost = billed / 1e6 * price
    print(f"{len(usage)}/{n_shards} shards done, {billed} tokens billed, ~${cost:.2f}")
