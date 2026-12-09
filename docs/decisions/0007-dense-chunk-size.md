# 0007. Chunks of 512 tokens for dense retrieval

- Status: Accepted
- Date: 2026-12-09

## Context

Decision 0006 left the chunk size of dense retrieval to be measured with a dense model. The same
model, `text-embedding-3-small` (Azure OpenAI, Global Standard deployment, 1,536 dimensions, vectors
stored in float16), embedded `hard_50k` three times, each chunk prefixed with its document title.
Search is exact (cosine similarity against every chunk, `src/enterprise_rag/dense.py`), 200 chunks
are fetched, mapped back to documents and deduplicated.

The tokens billed do not depend on the chunk size: 68.4 M tokens at 1,024, 69.3 M at 512 and 71.6 M
at 256 (the title is repeated in front of more chunks), about $1.40 per size. With a quota of
250,000 then about 410,000 tokens per minute, each run took about three hours.

Results on the 235 dev questions (`evals/results/r3_dense_hard_50k_c*`):

| `hard_50k` | Chunks | recall@5 | recall@10 | recall@50 | MRR@10 | semantic @10 | semantic @50 |
|---|---|---|---|---|---|---|---|
| BM25, whole documents | 50,000 | 0.614 | 0.666 | 0.786 | 0.560 | 0.323 | 0.468 |
| Dense, 1,024 tokens | 90,645 | 0.499 | 0.576 | 0.748 | 0.459 | 0.290 | 0.484 |
| Dense, 512 tokens | 166,701 | 0.553 | 0.622 | 0.759 | 0.518 | 0.339 | 0.484 |
| Dense, 256 tokens | 333,645 | 0.538 | 0.615 | 0.789 | 0.512 | 0.306 | 0.581 |

Large chunks are clearly worse (recall@10 4.6 points below 512, about eleven questions): one vector
for 864 tokens on average dilutes the passage that answers. 512 and 256 are within two questions at
the top of the ranking; 256 is better in depth (recall@50 up 3 points, up 10 points on `semantic`).

These absolute numbers are inflated by `hard_50k` (decision 0008): on the full corpus, the 512-token
run gets 0.549. The comparison between sizes stays valid in direction, since all three share the
model and the collection.

## Decision

- Dense retrieval uses chunks of 512 tokens, titles as prefix, no overlap.
- 256 tokens stays a candidate for the reranking step (R6), where a deeper candidate list matters;
  to be measured there, not chosen now.

## Consequences

- Paid embedding models run once, at 512 tokens.
- 512 halves the number of vectors compared with 256, which matters for storage and search speed
  in R4.
- No dense configuration beats BM25 on recall@10 so far; the two methods miss different questions
  (on `hard_50k`, BM25 is better on 45 questions, dense on 28), which motivates hybrid search (R5).

## Options considered

- 1,024 tokens: fewer vectors, measured worse.
- 256 tokens: best depth, but twice the vectors and a slightly worse top of the ranking.
- Choosing the size with the paid model: three times its cost for a decision the cheap model makes.
