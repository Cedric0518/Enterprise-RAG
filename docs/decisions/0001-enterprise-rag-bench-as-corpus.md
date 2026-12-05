# 0001. EnterpriseRAG-Bench as the corpus

- Status: Accepted
- Date: 2026-12-05

## Context

RAG tutorials use small, clean corpora where most choices look equivalent. Company knowledge is
different: many tools, heavy volume skew, near-duplicates, outdated and conflicting facts, internal
jargon. EnterpriseRAG-Bench (Onyx, MIT license) simulates such a company with 511,962 documents from
9 sources and 500 questions, each with expected documents, a reference answer and answer facts, plus
official evaluation scripts.

## Decision

Use EnterpriseRAG-Bench as the only corpus. Keep the data out of the repository: it is downloaded
into `data/`, which Git ignores, and files in `evals/` hold ids and scores only.

## Consequences

- Paid APIs (embeddings, reranking) cannot run on all 512k documents on a personal budget, so those
  steps use a subset (step D2). Subset results compare configurations with each other, not with the
  public leaderboard.
- The corpus is synthetic: no privacy risk, but some patterns of real company data may be missing.

## Options considered

- A public corpus such as BEIR or MS MARCO: well studied, but it does not look like company data.
- Real company documents: realistic, but private and impossible to publish.
