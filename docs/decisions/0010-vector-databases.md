# 0010. Vector databases: pgvector and Pinecone both match exact search

- Status: Accepted
- Date: 2026-12-12

## Context

R3 searched vectors exactly (cosine against every chunk, `src/enterprise_rag/dense.py`): perfect
recall, but a cost that grows with the collection. Vector databases search approximately instead.
R4 loads the same 176,201 Cohere Embed 5 Pro vectors (`hard_v2_50k`, 512-token chunks, 1,536
dimensions, decision 0009) into two of them and asks the same 235 dev questions, 200 chunks per
question, mapped back to documents as before.

- pgvector, in Docker on the development laptop (`compose.yaml`), vectors stored as `halfvec`,
  HNSW index with m = 16 and ef_construction = 64 (`scripts/11_load_pgvector.py`).
- Pinecone, serverless index on the free Starter plan (AWS us-east-1), float32 vectors, cosine,
  the `doc_id` as metadata (`scripts/13_load_pinecone.py`).

`scripts/12_run_vector_db.py` measures both the same way: retrieval metrics, the share of the exact
top-200 chunks each database returns (overlap), and the latency of each query after one warm-up
query.

| `hard_v2_50k`, Cohere Embed 5 Pro | recall@10 | recall@50 | MRR@10 | Overlap with exact | Median latency | 95th percentile |
|---|---|---|---|---|---|---|
| Exact search (R3) | 0.763 | 0.884 | 0.665 | 1.000 | | |
| pgvector, ef_search 400 | 0.763 | 0.880 | 0.665 | 0.979 | 16.2 ms | 37.7 ms |
| pgvector, ef_search 200 | 0.751 | 0.862 | 0.654 | 0.940 | 9.8 ms | 33.9 ms |
| pgvector, ef_search 100 | 0.746 | 0.854 | 0.654 | 0.917 | 11.7 ms | 22.2 ms |
| pgvector, ef_search 40 (default) | 0.723 | 0.823 | 0.638 | 0.879 | 10.2 ms | 19.1 ms |
| Pinecone, default settings | 0.763 | 0.883 | 0.663 | 0.989 | 42.0 ms | 84.5 ms |

Loading: pgvector took 7 seconds to copy the vectors and 58 seconds to build the index (1.4 GB with
the index); Pinecone took 159 seconds from creating the index to all vectors being searchable. The
235 Pinecone queries (plus the warm-up) used 472 read units, about 2 per query, against 1 million
per month on the free plan.

pgvector latency includes only the trip between Python and a container on the same machine;
Pinecone latency includes a round trip from Toronto to AWS us-east-1. The latency columns compare
deployments, not search engines.

Two findings about defaults:
- With pgvector's default `hnsw.ef_search` of 40, recall@10 drops 4 points (about nine questions)
  without any error. The quality cost of the default is invisible unless measured against exact
  search.
- The `pgvector/pgvector:pg17` image moved from pgvector 0.8.7 to 1.0.0 on 2026-12-08. Version
  1.0.0 turns iterative HNSW scans on by default (`hnsw.iterative_scan = strict_order`): a query now
  returns as many rows as its LIMIT even when ef_search is smaller, where 0.8 stopped at ef_search
  rows. The same `compose.yaml` therefore gave different behaviour depending on when the image was
  pulled.

## Decision

- Both databases are accepted as the store for dense retrieval: at the settings above, neither
  loses a question at recall@10 compared with exact search.
- pgvector is pinned by image digest in `compose.yaml` (pgvector 1.0.0, PostgreSQL 17.12), and runs
  with `hnsw.ef_search = 400`, set explicitly.
- Later experiments (hybrid search in R5, reranking in R6) keep using saved rankings from exact
  search, so that their results do not depend on a database's approximation; the database is a
  deployment choice measured here once.

## Consequences

- In a product, the choice between the two is about operations, not quality: pgvector keeps vectors
  next to the rest of the data in a database the team already runs, and is fastest when the
  application sits next to it; Pinecone removes the database to operate and scale, at the cost of a
  network hop and per-operation billing beyond the free plan.
- Loading the vectors into Pinecone used a large share of the free plan's monthly write units;
  `13_load_pinecone.py` refuses to replace an existing index unless asked.
- Any tutorial or benchmark using a moving image tag may not be reproducible; tags are pinned by
  digest in this repository from now on.

## Options considered

- pgvector with default settings: 4 points lower at recall@10.
- pgvector `vector` (float32) instead of `halfvec`: twice the memory for vectors already stored in
  float16.
- Other databases (Qdrant, Weaviate, Milvus, Azure AI Search): not measured; the two compared cover
  the main choice between a database the team runs and a managed service.
