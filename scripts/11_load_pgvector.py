"""Load the chunk vectors of an embedding run into Postgres (pgvector) and build an HNSW index."""

import argparse
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
from pgvector import HalfVector
from pgvector.psycopg import register_vector

from enterprise_rag.embeddings import model_name

parser = argparse.ArgumentParser()
parser.add_argument("--subset", default="hard_v2_50k", help="name used in the chunk file")
parser.add_argument("--chunk-size", type=int, default=512, help="token budget of the chunks")
parser.add_argument("--m", type=int, default=16, help="HNSW: links per vector")
parser.add_argument("--ef-construction", type=int, default=64, help="HNSW: build-time candidates")
args = parser.parse_args()

model = model_name()
run_dir = Path(f"data/embeddings/{args.subset}_c{args.chunk_size}_{model}")
chunk_file = f"data/processed/chunks_{args.subset}_{args.chunk_size}.parquet"
chunks = pd.read_parquet(chunk_file, columns=["uid", "doc_id"])
pattern = "part-[0-9][0-9][0-9][0-9][0-9].npy"
parts = [np.load(p, mmap_mode="r") for p in sorted(run_dir.glob(pattern))]
if sum(len(p) for p in parts) != len(chunks):
    raise SystemExit(f"{run_dir} does not hold one vector per chunk")
dimension = parts[0].shape[1]
uids, doc_ids = chunks.uid.tolist(), chunks.doc_id.tolist()

with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as con:
    con.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(con)
    con.execute("DROP TABLE IF EXISTS chunks")
    con.execute(
        f"CREATE TABLE chunks (id integer PRIMARY KEY, uid text, doc_id text, "
        f"embedding halfvec({dimension}))"
    )

    start = time.time()
    row = 0
    copy_sql = "COPY chunks (id, uid, doc_id, embedding) FROM STDIN WITH (FORMAT BINARY)"
    with con.cursor() as cur, cur.copy(copy_sql) as copy:
        copy.set_types(["int4", "text", "text", "halfvec"])
        for part in parts:
            for vector in part:
                copy.write_row([row, uids[row], doc_ids[row], HalfVector(vector)])
                row += 1
    loaded = time.time() - start
    print(f"{row} vectors loaded in {loaded:.0f} s", flush=True)

    start = time.time()
    con.execute("SET maintenance_work_mem = '1GB'")
    con.execute(
        f"CREATE INDEX ON chunks USING hnsw (embedding halfvec_cosine_ops) "
        f"WITH (m = {args.m}, ef_construction = {args.ef_construction})"
    )
    indexed = time.time() - start
    size = con.execute("SELECT pg_size_pretty(pg_total_relation_size('chunks'))").fetchone()[0]
print(f"HNSW index (m={args.m}, ef_construction={args.ef_construction}) built in {indexed:.0f} s")
print(f"table with index: {size}")
