# 0011. Hybrid search: reciprocal rank fusion does not beat Cohere Embed 5 alone

- Status: Accepted
- Date: 2026-12-13

## Context

BM25 and dense retrieval fail on different questions (decision 0008: of the top-50 decoys of each
method on the full corpus, about 1 in 4 fools both). Hybrid search fuses their rankings. R5 uses
reciprocal rank fusion (RRF, `src/enterprise_rag/fusion.py`): each ranking gives a document
1 / (k + rank), the totals are sorted. RRF uses ranks only, so BM25 scores and cosine similarities
need no calibration.

`scripts/14_run_hybrid.py` fuses the saved top-50 document rankings of each method question by
question (exact search for dense, decision 0010) and evaluates the result like any other run. To
avoid tuning on the 235 dev questions, the settings were fixed before any result: k = 60 (the value
of the original RRF paper) and equal weights. No other value was tried.

Recall@10 on `hard_v2_50k`, 235 dev questions:

| | All | semantic (62) | basic (88) | recall@5 | recall@50 | MRR@10 |
|---|---|---|---|---|---|---|
| BM25 | 0.662 | 0.306 | 0.784 | 0.611 | 0.786 | 0.550 |
| text-embedding-3-small | 0.549 | 0.274 | 0.625 | 0.505 | 0.653 | 0.464 |
| Cohere Embed 5 Pro | 0.763 | 0.484 | 0.875 | 0.708 | 0.884 | 0.665 |
| BM25 + small, RRF | 0.678 | 0.339 | 0.807 | 0.595 | 0.782 | 0.578 |
| BM25 + Cohere, RRF | 0.746 | 0.403 | 0.886 | 0.705 | 0.880 | 0.666 |

BM25 + Cohere, question by question against Cohere alone: 18 questions improve, 16 get worse, 201
do not change. On the 16 that get worse, Cohere alone had found every expected document (recall@10
of 1.0) and BM25 almost none (0.04). Of the 92 documents that entered the fused top 10 on those
questions, 87 were in both rankings: documents on the same subject, with the same words, that do
not hold the answer. RRF rewards agreement between the two lists; in this corpus, decoys agree.
Choosing the better of the two methods for each question would reach 0.815: the two methods are
complementary, but RRF cannot tell which one to trust, because it never reads the documents.

BM25 + small, two methods of closer strength: recall@10 rises 1.6 points above BM25 (about four
questions, within the noise of 235 questions), while recall@5 drops 1.6 points and recall@50 does
not move. The cheap hybrid stays 8.5 points below Cohere alone.

## Decision

- No fusion in the retrieval pipeline: first-stage retrieval is Cohere Embed 5 Pro alone.
- The candidates passed to the reranker in R6 are Cohere's top 50 documents (recall@50 0.884),
  not the fused list (0.880).
- RRF stays in the repository (`fusion.py`, `14_run_hybrid.py`) as a measured baseline.

## Consequences

- One index to build and run instead of two; BM25 is no longer needed in production, only as the
  baseline of the evaluation.
- The gap between Cohere alone (0.763) and the per-question best of the two methods (0.815) is the
  target for R6: a reranker reads the documents, which rank fusion cannot do.
- A cheaper embedding model does not become competitive by adding BM25: on this corpus, the
  embedding model matters more than the fusion.
- The result holds for this corpus, these two fusion settings and the dev questions; the test
  questions, kept aside, will check it at the end.

## Options considered

- Weighted RRF or another k: may recover a point or two, but choosing the weights on the same 235
  questions would fit them to these questions; not tried.
- Fusing normalised scores instead of ranks: needs calibrating each method's scores, which RRF
  avoids; not tried.
- Fusing BM25, small and Cohere together: small is weaker than both and would add noise; not tried.
