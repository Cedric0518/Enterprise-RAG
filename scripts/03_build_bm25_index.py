"""Build a BM25 index of the corpus with Tantivy, stored on disk."""

import argparse
import re
import shutil
import time
from pathlib import Path

import pyarrow.parquet as pq
import tantivy

CORPUS = Path("data/processed/corpus.parquet")
FIELD_HEADER = re.compile(r"(?m)^[a-z_]+:\n")

parser = argparse.ArgumentParser()
parser.add_argument("--strip-headers", action="store_true", help="remove lines like 'description:'")
parser.add_argument("--subset", help="index only the uids listed in evals/subsets/<SUBSET>.txt")
parser.add_argument("--chunks", type=int, help="index data/processed/chunks_<SUBSET>_<CHUNKS>.parquet")
args = parser.parse_args()

name = "bm25"
if args.strip_headers:
    name += "_no_headers"
keep = None
if args.subset:
    name += f"_{args.subset}"
    keep = set(Path(f"evals/subsets/{args.subset}.txt").read_text().split())
    source = CORPUS
if args.chunks:
    source = Path(f"data/processed/chunks_{args.subset}_{args.chunks}.parquet")
    name += f"_c{args.chunks}"
    keep = None
index_dir = Path("data/indexes") / name

if index_dir.exists():
    shutil.rmtree(index_dir)
index_dir.mkdir(parents=True)

builder = tantivy.SchemaBuilder()
builder.add_text_field("uid", stored=True, tokenizer_name="raw")
builder.add_text_field("doc_id", stored=True, tokenizer_name="raw")
builder.add_text_field("title", tokenizer_name="en_stem")
builder.add_text_field("content", tokenizer_name="en_stem")
schema = builder.build()

index = tantivy.Index(schema, path=str(index_dir))
writer = index.writer(heap_size=500_000_000)

start = time.time()
n = 0
corpus = pq.ParquetFile(source)
for batch in corpus.iter_batches(batch_size=20_000, columns=["uid", "doc_id", "title", "content"]):
    for row in batch.to_pylist():
        if keep is not None and row["uid"] not in keep:
            continue
        if args.strip_headers:
            row["content"] = FIELD_HEADER.sub("", row["content"])
        writer.add_document(tantivy.Document(**row))
        n += 1
writer.commit()
writer.wait_merging_threads()
print(f"{n} documents indexed in {index_dir} in {time.time() - start:.0f} s")
