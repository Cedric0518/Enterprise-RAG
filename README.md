# Enterprise-RAG

[![CI](https://github.com/Cedric0518/Enterprise-RAG/actions/workflows/ci.yml/badge.svg)](https://github.com/Cedric0518/Enterprise-RAG/actions/workflows/ci.yml)

A hands-on study of RAG architecture choices on EnterpriseRAG-Bench (512k synthetic company
documents). Each step changes one component, measures it on the same questions, and records the
decision.

> **Status: getting started.** The next step is D1, corpus and exploration. Progress is tracked in
> the [issues](https://github.com/Cedric0518/Enterprise-RAG/issues).

## What makes it different

| Most RAG tutorials | This repository |
|---|---|
| A few PDFs or Wikipedia pages | 511,962 documents from 9 company tools (Slack, Gmail, Jira, Confluence...), with near-duplicates, outdated facts and conflicting versions |
| One pipeline, shown working | One component changed at a time, measured on the same questions |
| Vendor benchmark numbers | Measurements on this corpus, with the reading rule written before the run |
| Choices left implicit | Every questionable choice recorded in [`docs/decisions/`](docs/decisions/README.md) |
| One final score | Results per question type, with cost and latency |

## Architecture

```mermaid
flowchart LR
    C[(Corpus: 512k documents)] --> K[BM25]
    C --> E[Cohere Embed 5]
    E --> V[(Vector store: Pinecone or pgvector)]
    Q[Question] --> K
    Q --> V
    K --> F[Fusion]
    V --> F
    F --> R[Reranker: Rerank 5 or Jev]
    R --> A[Answer or refusal]
    A --> S[Official evaluation]
```

- Retrieval is scored with recall@k and MRR against the benchmark's expected documents, tuned on a
  development split; the test split is used only for final results.
- Steps R1 to R6 each add or replace one box, so every change is measured on its own.
- Answers (step G1) are scored with the benchmark's official evaluation scripts.

## Repository layout

Folders appear as the steps need them.

```text
.github/                  issue and pull request templates, CI, Dependabot
docs/decisions/           one record per decision, never edited after the fact
evals/                    splits, subsets and result reports: ids and scores, no documents
notebooks/                exploration
scripts/                  numbered pipeline steps, plus the GitHub setup script
src/enterprise_rag/       code shared by scripts and notebooks
tests/                    unit tests, metrics first
data/                     local only, ignored by Git: raw download and processed corpus
```

## Data

The corpus is [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench) by Onyx
(MIT license): a synthetic company, Redwood Inference, with 511,962 documents and 500 questions. No
document is stored in this repository. Step D1 adds a script that downloads the corpus from Hugging
Face into `data/`, which Git ignores.

## How this repository is run

- One issue per step, one branch per issue, one pull request that closes it (`Closes #n`).
- `main` is protected: pull requests only, and the `ci-ok` check (ruff) must pass.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/), in English:
  `feat(eval): add recall@k and MRR`.
- A choice someone could question later gets a short record in `docs/decisions/`.
- No corpus document and no API key is ever committed: `data/` and `.env` are ignored by Git.

## License

MIT, see [LICENSE](LICENSE). The EnterpriseRAG-Bench dataset is MIT-licensed by Onyx; cite it as
shown in [its repository](https://github.com/onyx-dot-app/EnterpriseRAG-Bench).
