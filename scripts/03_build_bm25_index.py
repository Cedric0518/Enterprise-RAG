"""Build a BM25 index of the corpus with Tantivy, stored on disk."""

import shutil
import time
from pathlib import Path

import pyarrow.parquet as pq
import tantivy

CORPUS = Path("data/processed/corpus.parquet")
INDEX = Path("data/indexes/bm25")

if INDEX.exists():
    shutil.rmtree(INDEX)
INDEX.mkdir(parents=True)

builder = tantivy.SchemaBuilder()
builder.add_text_field("uid", stored=True, tokenizer_name="raw")
builder.add_text_field("doc_id", stored=True, tokenizer_name="raw")
builder.add_text_field("title", tokenizer_name="en_stem")
builder.add_text_field("content", tokenizer_name="en_stem")
schema = builder.build()

index = tantivy.Index(schema, path=str(INDEX))
writer = index.writer(heap_size=500_000_000)

start = time.time()
n = 0
corpus = pq.ParquetFile(CORPUS)
for batch in corpus.iter_batches(batch_size=20_000, columns=["uid", "doc_id", "title", "content"]):
    for row in batch.to_pylist():
        writer.add_document(tantivy.Document(**row))
        n += 1
writer.commit()
writer.wait_merging_threads()
print(f"{n} documents indexed in {time.time() - start:.0f} s")