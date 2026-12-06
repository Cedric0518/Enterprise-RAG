# 0002. Corpus format and primary key

- Status: Accepted
- Date: 2026-12-05

## Context

The corpus is downloaded from Hugging Face as one Parquet file: 511,962 documents from 9 sources,
with `doc_id`, `source_type`, `title` and `content`. Exploration (`notebooks/00_exploration.ipynb`)
showed three facts that shape every later step:

- `doc_id` is not unique: 4 ids appear twice, as two versions of the same document. One of them is
  expected by `qst_0413`, a `conflicting_info` question that needs both versions.
- The answers are not where most documents are. Slack is 55.8% of the corpus but 10.9% of the
  expected documents; Confluence is 1.0% of the corpus but 29.6%, Jira 1.2% but 16.3%.
- The corpus holds about 609 million tokens (tiktoken `o200k_base`, estimated on 3,000 documents).

## Decision

Every step reads one table, `data/processed/corpus.parquet`, built from the raw download by
`scripts/01_build_corpus.py` and never edited by hand. Each row gets `uid = doc_id + "#n"`, unique
by construction: `uid` is the storage key (indexes, vector stores), `doc_id` stays the evaluation
key, because the benchmark scores documents by `doc_id`.

## Consequences

- One source of truth, rebuilt from the raw file in about 20 seconds when a cleaning rule changes.
- Vector stores must be keyed on `uid`: keyed on `doc_id`, the second version of a duplicated
  document would silently overwrite the first.
- Scores are computed on `doc_id`, so a hit on either version of a duplicated document counts.
- Indexing the full corpus with Cohere Embed 5 would cost about $49 (Fast) to $73 (Pro) per run.
  Paid experiments will run on a subset (step D2), measured against the full corpus with BM25.
- A retriever that simply surfaces Slack threads will look busy and miss most answers. Weighting
  sources by hand is ruled out: it would tune the system on the test answers.

## Options considered

- Deduplicate on `doc_id`: drops one version of each pair and makes `qst_0413` unanswerable.
- Use `doc_id` as the storage key: same loss, without any error message.
- Use the GitHub release (`all_documents.zip`, one text file per document): same documents but no
  field headers and no SQL access. Kept locally in `data/raw/` to test, in step R1, whether field
  headers such as `description:` help or hurt BM25.
- Load the corpus with pandas: 4.7 GB of RAM at peak on an 8 GB machine; DuckDB queries the
  Parquet file in place and stays under 1.4 GB.
