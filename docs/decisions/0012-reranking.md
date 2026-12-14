# 0012. Reranking: Cohere Rerank 5 Pro over the top 50 of Cohere Embed 5

- Status: Accepted
- Date: 2026-12-14

## Context

After R5 (decision 0011), first-stage retrieval is Cohere Embed 5 Pro alone: recall@10 0.763 and
recall@50 0.884 on `hard_v2_50k`, 235 dev questions. Its top 50 holds the answer far more often than
its top 10 shows. A reranker reads each (question, document) pair together and reorders the
candidates; it cannot recover a document outside them, so 0.884 is the ceiling.

Two rerankers, compared on the same input (`scripts/15_run_rerank.py`): the top 50 documents of
Cohere Embed 5, title then content, cut at 4,000 tokens (100 candidate documents were longer and
lost their end).

- Cohere Rerank 5 Pro (`rerank-v5.0-pro`): one call per question with the 50 documents.
- TypeSafe Jev (`jev-1.14.0`, pinned): a decision model, not a reranker. One yes/no question
  (`Noul`) per document, "does the document contain information that answers the question, fully or
  in part", written before any result and not changed after; the probability of yes is the score.

Every score is cached in `data/rerank/`, so reruns cost nothing.

| `hard_v2_50k`, 235 dev questions | recall@5 | recall@10 | recall@50 | MRR@10 | semantic recall@10 |
|---|---|---|---|---|---|
| Cohere Embed 5 Pro, no reranking | 0.708 | 0.763 | 0.884 | 0.665 | 0.484 |
| + Cohere Rerank 5 Pro | 0.842 | 0.868 | 0.884 | 0.816 | 0.710 |
| + Jev 1.14 | 0.815 | 0.843 | 0.884 | 0.831 | 0.710 |

| | Cost (estimate) | Time per question, median | 95th percentile |
|---|---|---|---|
| Cohere Rerank 5 Pro | about $0.90 for 17.9 M tokens | 495 ms | 589 ms |
| Jev 1.14, 8 calls in flight | about $0.75 for 17.9 M tokens | 676 ms | 851 ms |

Question by question, recall@10:
- Cohere Rerank improves 32 questions over no reranking and makes none worse. Jev improves 27 and
  makes 12 worse.
- Cohere Rerank beats Jev on 15 questions, Jev beats it on 2. On the rank of the first right document
  (MRR@10), Jev is ahead on 21 questions and Cohere on 16.
- The gap is in questions with several expected documents: with one expected document (189
  questions) 0.884 against 0.878; with three or more (25 questions) 0.703 against 0.568. Jev gives a
  probability close to 1 to many candidates (1,422 of 11,750 are above 0.9, about six per question),
  so it finds a first right document well but separates the next ones poorly.
- Both lift the semantic questions from 0.484 to 0.710, their recall@50: every rephrased question
  whose answer was among the candidates now has it in the top 10.

Calibration, share of expected documents per score bucket (11,750 candidate pairs):
- Cohere Rerank rises steadily: almost none below 0.7, 11% between 0.7 and 0.8, 42% between 0.8 and
  0.9, no score above 0.9.
- Jev: below 2% in every bucket under 0.9, not monotonic around 0.5, 17% above 0.9.
- The best score of a question separates questions whose answer is among the candidates from those
  where it is not: Cohere median 0.828 against 0.669; Jev 0.970 against 0.940.

"Expected" means listed by the benchmark. A candidate that is not listed may still hold part of the
answer (the corpus has near-duplicates and conflicting versions), so these shares are lower bounds,
for both rerankers alike.

Where Jev could sit in a RAG pipeline, and why R6 measures it as a reranker:
- Before retrieval, as a guardrail or router (in scope or not, which method to trust): the
  benchmark has no out-of-scope questions, so it cannot be measured here.
- After retrieval, as a reranker: measurable against the expected documents, on the same input as
  Cohere Rerank. Chosen for R6.
- Before generation, as a relevance gate that refuses when no candidate passes a threshold: uses
  the same scores; tested in G1 on the questions without an answer.
- After generation, to check that each claim is supported by its cited passage: needs answers, G1.

## Decision

- The retrieval pipeline is Cohere Embed 5 Pro, top 50 documents, reranked by Cohere Rerank 5 Pro.
- Jev is not used as the reranker.
- The refusal threshold in G1 is built on Cohere Rerank scores first; Jev stays a candidate for that
  gate and for the citation check, where its role is a yes/no decision rather than an order.
- The configuration is run once on the test questions before the project's conclusions, as planned.

## Check on the test questions

The 250 test questions had not been used before. The configuration above was run on them once
(235 with an expected document), after a reading rule was written in the R6 issue: the dev
conclusions hold if the order BM25 < Cohere Embed 5 < Cohere Embed 5 + Rerank 5 holds at recall@10,
and if the final recall@10 is within 0.05 of dev.

| recall@10 | Dev | Test |
|---|---|---|
| BM25 | 0.662 | 0.613 |
| Cohere Embed 5 Pro | 0.763 | 0.756 |
| Cohere Embed 5 Pro + Cohere Rerank 5 Pro | 0.868 | 0.885 |

Both conditions hold: the order is the same and the final recall@10 is 0.017 above dev. On test,
recall@50 of the first stage is 0.900 and reranking brings recall@10 to 1.5 points of it; semantic
questions reach 0.810. Completeness questions stay low (0.344 at recall@10, 0.491 at recall@50):
their expected documents are mostly missing from the candidates, a first-stage limit.

## Consequences

- Reranking is the largest single gain of the project so far: 10.5 points of recall@10 for about
  $0.90 per 235 questions and half a second per question.
- The top 10 is now 1.6 points from what the first stage can offer (0.868 against 0.884). Further
  gains must come from the first stage (a deeper candidate list, or the 11.6% of questions whose
  answer is not in the top 50).
- Cohere Rerank scores have a usable scale for a threshold; Jev's yes/no question saturates near 1
  and would need a stricter question to serve as a gate, which must be written before seeing G1
  results.

## Options considered

- Jev as the reranker: cheaper per token, better at placing the first right document, worse at
  ranking several right documents and makes 12 questions worse.
- Rewording the Jev question or using its Score type after seeing these results: would fit the
  question to the dev set; not done.
- Reranking chunks instead of whole documents: whole documents fit both rerankers, except 100 cut
  at 4,000 tokens; not tried.
- Reranking the fused BM25 + Cohere list: decision 0011, recall@50 0.880 against 0.884.
