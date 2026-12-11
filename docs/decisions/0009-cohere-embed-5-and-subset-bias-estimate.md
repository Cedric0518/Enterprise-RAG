# 0009. Cohere Embed 5 Pro for dense retrieval, with a full-corpus estimate of the subset bias

- Status: Accepted
- Date: 2026-12-11

## Context

Decision 0008 moved every comparison to `hard_v2_50k`, which contains the top-50 decoys of BM25 and
of `text-embedding-3-small` on the full corpus, plus a random fill (13,497 documents, each standing
for about 35 documents of the rest of the corpus). It left one limit: a third method has decoys of
its own, which the subset may miss.

Cohere Embed 5 Pro (`embed-v5.0-pro`) was first deployed in Microsoft Foundry, sold directly by
Azure, but the deployment had a quota of 20,000 tokens per minute (about 61 hours for the subset).
It was called through Cohere's own API instead: same model, $0.12 per million tokens, an
announced limit of 2,000 inputs per minute. Settings: 512-token chunks with the title as prefix
(decision 0007), `input_type` `search_document` for chunks and `search_query` for questions,
1,536 output dimensions (the size of `text-embedding-3-small`, for a fair comparison and the same
storage in R4), exact cosine search. The run billed 70.6 M tokens, $8.47, in 34 minutes.

Results on the 235 dev questions (`evals/results/r3_*hard_v2_50k*`):

| `hard_v2_50k` | recall@5 | recall@10 | recall@50 | MRR@10 | semantic @10 | semantic @50 |
|---|---|---|---|---|---|---|
| BM25 | 0.611 | 0.662 | 0.786 | 0.550 | 0.306 | 0.468 |
| `text-embedding-3-small` | 0.505 | 0.549 | 0.653 | 0.465 | 0.274 | 0.371 |
| Cohere Embed 5 Pro | 0.708 | 0.763 | 0.884 | 0.665 | 0.484 | 0.710 |

To estimate the remaining bias, `scripts/10_subset_bias.py` uses the fill as a random sample of the
rest of the corpus: for each expected document a method ranks, every fill document ranked above it
stands for about `N` documents of the full corpus (`N` = rest of the corpus / fill), so its rank on
the full corpus is estimated as `rank + (N - 1) x fill documents above it`.

The estimator was checked first on a case whose answer is known: `text-embedding-3-small` on
`hard_50k` (decoys from BM25 only, `N` about 17), measured at 0.549 on the full corpus. Reading
rule fixed before the result: the estimator is accepted if it lands within 0.02 of the measured
values.

| `text-embedding-3-small`, `hard_50k` | Subset | Estimated full corpus | Measured full corpus |
|---|---|---|---|
| recall@5 | 0.553 | 0.526 | 0.505 |
| recall@10 | 0.622 | 0.561 | 0.549 |
| recall@50 | 0.759 | 0.657 | 0.653 |

The estimator recovers most of the 7-point bias at recall@10 and stays within 0.012 of the truth
there (within 0.021 at recall@5, slightly optimistic in both cases).

Applied to Cohere on `hard_v2_50k`: 96 % of its wrong top-10 documents are decoys of BM25 or of the
small model, and only 0.16 fill document per question reaches its top 10 (1.39 for the small model
on `hard_50k`). Estimated full-corpus recall: 0.704 at 5, 0.755 at 10, 0.832 at 50.

## Decision

- Cohere Embed 5 Pro, called through Cohere's API, is the dense model of the following steps
  (vector databases in R4, hybrid search in R5, reranking in R6), with the settings above.
- Results on a subset are reported with their full-corpus estimate from `10_subset_bias.py`, and
  the estimator's own error on the known case (about one point at recall@10, optimistic).

## Consequences

- On the full corpus, Cohere is expected around 0.74 to 0.755 at recall@10, against 0.678 for BM25
  and 0.549 for the small model: the first dense model that beats keyword search here, mostly on
  `semantic` questions (0.484 against 0.306 for BM25 on the subset).
- The subset still flatters Cohere in depth (recall@50 about 5 points), which matters for the
  reranking step, where candidates come from the top 50.
- Every run now saves its ranking (`*_run.json`), which hybrid search will fuse.
- A second paid provider (Cohere) adds a bill outside Azure; the vectors are kept on disk so that
  R4 does not pay again.

## Options considered

- Foundry deployment of the same model: one bill, but a quota that made the run take days.
- OpenRouter: same model and price through one OpenAI-compatible API, with an intermediary and a
  fee on credits.
- Embed 5 Fast ($0.08 per million tokens): cheaper, not measured; a possible follow-up to ask
  whether Pro is worth 50 % more.
- Running Cohere on the full corpus or on `hard_v2_100k` to measure the bias directly: about $50
  to $75, or about $8 more, for a bias the validated estimator puts at about one point.
