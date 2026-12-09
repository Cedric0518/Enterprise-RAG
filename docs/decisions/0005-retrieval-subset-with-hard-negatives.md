# 0005. Retrieval subset with hard negatives

- Status: Replaced by 0008
- Date: 2026-12-06

## Context

The paid steps (dense embeddings in R3, vector databases in R4, reranking in R6) cost money and
time in proportion to the number of documents. Embedding the full corpus of 511,962 documents
would cost about $49 to $73 per run with Cohere Embed 5, and the vectors would not fit comfortably
in the 8 GB of RAM of the development laptop. These steps therefore run on a subset of 50,000
documents.

A subset changes the difficulty of the test. Every expected document can be kept, so no question
loses its answer; what changes is the number of documents that look like the answer without being
it. A subset with fewer such documents makes every method look better than it is on the real
corpus.

`scripts/05_build_subsets.py` builds two subsets of 50,000 documents (seed 42):

- `hard_50k`: the 723 expected documents of all 500 questions, plus 20,352 hard negatives (the top
  50 BM25 results of each of the 500 questions on the full corpus, minus the expected documents),
  completed with documents drawn at random.
- `random_50k`: the same 723 expected documents, completed only with documents drawn at random.

The same BM25 run (decision 0004) on the 235 dev questions with an expected document
(`evals/results/d2_*`):

| | recall@5 | recall@10 | recall@50 | MRR@10 |
|---|---|---|---|---|
| Full corpus, all questions | 0.616 | 0.678 | 0.786 | 0.578 |
| `hard_50k`, all questions | 0.614 | 0.666 | 0.786 | 0.560 |
| `random_50k`, all questions | 0.771 | 0.818 | 0.931 | 0.730 |
| Full corpus, `semantic` (62) | 0.258 | 0.339 | 0.452 | 0.186 |
| `hard_50k`, `semantic` (62) | 0.258 | 0.323 | 0.468 | 0.166 |
| `random_50k`, `semantic` (62) | 0.468 | 0.532 | 0.823 | 0.343 |

The random subset inflates recall@10 by 14 points overall and by 19 points on `semantic` questions,
with the same method. The hard subset stays within 0.012 of the full corpus on recall@10, about
three questions out of 235. It is even slightly harder, most likely because the inverse document
frequency of BM25 is computed on a collection enriched with documents that share the questions'
words, so those words weigh less.

## Decision

- Every step that runs on a subset uses `hard_50k`. `random_50k` is kept only as the comparison
  that justifies this choice.
- Results on `hard_50k` are compared with BM25 on `hard_50k`, never with BM25 on the full corpus.
- The lists of document identifiers are committed in `evals/subsets/` (2 MB each, identifiers only,
  no text), so later steps do not depend on rebuilding the BM25 index.
- Hard negatives are selected for test questions too, so that the final test run happens on the
  same collection. This is not leakage: the selection uses only BM25 on the full corpus, never the
  results of a system being evaluated.

## Consequences

- Paid runs process about a tenth of the documents of a full-corpus run (hard negatives may be
  longer than average, so the exact cost is measured in R3), and their scores stay comparable with the
  full-corpus baseline for BM25.
- Known limitation: the hard negatives were chosen by BM25, so they are documents that share
  words with the questions. A dense model is confused by documents that share meaning, and some of
  those may be missing from `hard_50k`; the subset could then flatter dense methods.
- Planned check, in R3: one Azure OpenAI embedding model runs on the full corpus and on `hard_50k`.
  Reading rule, fixed before the results: if recall@10 differs by 0.02 or less (about five
  questions), the subset is accepted for dense methods too; otherwise the gap is reported next to
  every dense result on the subset.

## Options considered

- Random subset: simplest, but measured here as 14 points too easy.
- Full corpus for every step: the most faithful, but about ten times the cost per paid run and too
  large for the development laptop; kept only for the R3 check above.
- Smaller subset (10,000 documents): cheaper, but keeps fewer hard negatives per question.
- Hard negatives from a dense model: would remove the BM25 bias, but requires embedding the full
  corpus first, which is the R3 check itself.
