# 0004. BM25 baseline with Tantivy

- Status: Accepted
- Date: 2026-12-06

## Context

Step R1 needs a keyword baseline on all 511,962 documents, on a laptop with 8 GB of RAM. Three
libraries were considered. `bm25s` keeps the whole index in memory: on an 8 GB machine it was
killed for lack of memory above 6 GB, before the texts were even loaded. DuckDB full-text search
was not tested. Tantivy (a Rust search engine with Python bindings) writes its index to disk: on
the same machine it indexed the corpus in 80 to 98 seconds with a 2.4 GB memory peak, and in 20
seconds on the M-series Mac; the index takes 789 MB.

Results on the 235 dev questions that have an expected document
(`evals/results/r1_bm25_dev_summary.csv`):

| | recall@5 | recall@10 | recall@50 | MRR@10 |
|---|---|---|---|---|
| All dev questions | 0.616 | 0.678 | 0.786 | 0.578 |
| `semantic` (62 questions) | 0.258 | 0.339 | 0.452 | 0.186 |
| `basic` (88 questions) | 0.750 | 0.795 | 0.898 | 0.620 |

Reading the failures showed why `semantic` questions fail: they paraphrase the document with other
words ("low bit math" for "lower-precision kernels", "eight high end inference accelerators" for
"8x A100", "North America" for "us-east"). BM25 matches words, not meaning, and is drawn to
documents that share surface words with the question.

Field headers such as `description:` or `comments:` appear in thousands of documents. Removing
them (`--strip-headers`) left the results unchanged: recall@10 0.678 in both cases, recall@5 0.620
instead of 0.616, MRR@10 0.577 instead of 0.578. One question moving changes a mean by 1/235, about
0.004, so these differences are one question at most. As expected, BM25 gives near-zero weight to
words present in so many documents.

## Decision

- BM25 runs on Tantivy, with an on-disk index of `title` and `content`, the `en_stem` tokenizer
  (lowercase and English stemming) and its lenient query parser; it returns the top 50 documents.
- Field headers are kept: removing them changes nothing measurable and would move the corpus away
  from the official data.
- This run is the baseline every later retrieval step must beat on the dev split.

## Consequences

- The baseline is free, reproducible (same scores on two machines) and fast enough to rerun at will.
- `semantic` questions are the clear target for dense retrieval (R3) and hybrid search (R5).
- recall@50 is 11 points above recall@10, so a reranker (R6) has documents to move up; for
  `semantic` questions, most expected documents are not in the top 50 at all, so reranking alone
  cannot fix them.
- Some Slack titles are file paths rather than channel names; to handle when documents are
  chunked (R2).

## Options considered

- `bm25s`: simplest Python API, but its in-memory index does not fit in 8 GB.
- DuckDB full-text search: same tool as the exploration, but not tested here and known to index
  large corpora slowly with fewer tuning options.
- The `default` tokenizer (no stemming): not measured; kept as a possible later experiment.
