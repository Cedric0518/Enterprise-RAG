# Enterprise-RAG

[![CI](https://github.com/Cedric0518/Enterprise-RAG/actions/workflows/ci.yml/badge.svg)](https://github.com/Cedric0518/Enterprise-RAG/actions/workflows/ci.yml)

A hands-on study of RAG architecture choices on EnterpriseRAG-Bench (512k synthetic company
documents). Each step changes one component, measures it on the same questions, and records the
decision.

> **Status: retrieval (R1 to R6) and answers (G1) done.** The pipeline answers the benchmark's 500
> questions with an overall score of 75.7 from the official evaluation. Every step is an
> [issue](https://github.com/Cedric0518/Enterprise-RAG/issues?q=is%3Aissue) closed by a pull
> request, and every choice is a [decision record](docs/decisions/README.md).

## What makes it different

| Most RAG tutorials | This repository |
|---|---|
| A few PDFs or Wikipedia pages | 511,962 documents from 9 company tools (Slack, Gmail, Jira, Confluence...), with near-duplicates, outdated facts and conflicting versions |
| One pipeline, shown working | One component changed at a time, measured on the same questions |
| Vendor benchmark numbers | Measurements on this corpus, with the reading rule written before the run |
| Choices left implicit | Every questionable choice recorded in [`docs/decisions/`](docs/decisions/README.md) |
| One final score | Results per question type, with cost and latency |
| The LLM judge taken on trust | The judge graded against 50 answers labelled by hand before its scores are used |

## Results

Retrieval: share of questions with an expected document in the top 10 (recall@10). Dev: the 235
answerable questions every choice was made on. Test: 235 other questions, run once at the end with
a reading rule written before. Measured on `hard_v2_50k`, a 50,000-document subset whose decoys
keep it as hard as the full corpus (decisions [0005](docs/decisions/0005-retrieval-subset-with-hard-negatives.md),
[0008](docs/decisions/0008-retrieval-subset-v2.md)).

| Step | Pipeline | Dev | Test | Decision |
|---|---|---|---|---|
| R1 | BM25 (Tantivy), whole documents | 0.662 | 0.613 | [0004](docs/decisions/0004-bm25-baseline.md) |
| R3 | OpenAI text-embedding-3-small, 512-token chunks | 0.549 | | [0007](docs/decisions/0007-dense-chunk-size.md) |
| R3 | Cohere Embed 5 Pro, 512-token chunks, exact search | 0.763 | 0.756 | [0009](docs/decisions/0009-cohere-embed-5-and-subset-bias-estimate.md) |
| R4 | Same vectors in pgvector (HNSW, ef_search 40 by default / 400) | 0.723 / 0.763 | | [0010](docs/decisions/0010-vector-databases.md) |
| R4 | Same vectors in Pinecone, default settings | 0.763 | | [0010](docs/decisions/0010-vector-databases.md) |
| R5 | BM25 + Cohere Embed 5, reciprocal rank fusion | 0.746 | | [0011](docs/decisions/0011-hybrid-search.md) |
| R6 | Cohere Embed 5, top 50 reranked by Jev 1.14 | 0.843 | | [0012](docs/decisions/0012-reranking.md) |
| R6 | Cohere Embed 5, top 50 reranked by Cohere Rerank 5 Pro | **0.868** | **0.885** | [0012](docs/decisions/0012-reranking.md) |

On the full corpus (511,962 documents), BM25 scores 0.678 and text-embedding-3-small 0.549.

Answers (G1): Claude Sonnet 5.5 answers from the 10 best reranked documents with the benchmark's
answer prompt; GPT-5.4 grades them through the benchmark's official evaluation, without its
correction step (decision [0013](docs/decisions/0013-answer-generation-and-judge.md)).

| | Dev | Test |
|---|---|---|
| Overall score (correctness x completeness) | 72.8 | 78.6 |
| Correct answers | 79.2% | 85.2% |
| Completeness | 81.3% | 83.8% |

All 500 questions: 75.7. When an expected document is among the 10 given to Claude, the answer is
correct 89% of the time (382 of 428); when none is, 5% (2 of 42).

For scale, the [official leaderboard](https://onyx.app/enterpriserag-bench) puts Onyx + GPT-5.4 at
72.4, OpenAI File Search at 61.0, Azure AI Search at 48.4 and LangChain at 25.0. The comparison is
indicative only: the leaderboard runs on the full corpus with the evaluation's correction step,
this run on a 50,000-document subset (slightly easier: about 1 point of retrieval recall, decision
0009) without it (harsher: GPT-5.4 failed 9 of 34 good answers on the judge exam, the kind of
error the correction step is meant to catch). It is not a leaderboard entry.

The judge's exam (decision [0014](docs/decisions/0014-judge-exam-and-decision-models.md)): 50
answers graded by hand first, then by GPT-5.4 and by three decision models (Jev 1.14, Gemini
Decision 2, Nemotron 3.5 Decision 8B), which return the probability of yes instead of text.

| Judge | Wrong answers caught | Good answers passed |
|---|---|---|
| GPT-5.4 | 15/16 | 25/34 |
| Jev 1.14 | 14/16 | 32/34 |
| Gemini Decision 2 | 13/16 | 31/34 |
| Nemotron 3.5 Decision 8B (at 0.5) | 6/16 | 34/34 |

On 4,862 question-document pairs (does this document answer this question?), Gemini Decision 2
separates relevant from irrelevant documents best (test AUC 0.891, against 0.841 for Nemotron and
0.787 for Jev). Nemotron ranks well but its scale is shifted: at 0.5 it says yes to 63% of the
irrelevant documents, and its best threshold, chosen on dev, is 0.9985. GPT-5.4 stays the judge.

## Architecture

```mermaid
flowchart LR
    Q[Question] --> E[Cohere Embed 5 Pro]
    C[(Corpus: 512-token chunks)] --> V[(Exact search, pgvector or Pinecone)]
    E --> V
    V -->|top 50 documents| R[Cohere Rerank 5 Pro]
    R -->|top 10| G{Best score below 0.4249?}
    G -->|yes| N[Not found]
    G -->|no| A[Claude Sonnet 5.5 answers]
    A --> S[Official evaluation, GPT-5.4 judge]
```

- Tested and not kept: BM25 alone (R1), hybrid search with reciprocal rank fusion (R5), Jev as a
  reranker (R6). Each has its decision record.
- Decision models (Jev, Gemini Decision 2, Nemotron 3.5 Decision) are not in the pipeline. They
  were measured beside it, as candidate judges and as a document filter, with thresholds chosen on
  dev and checked on test.
- Retrieval is scored with recall@k and MRR against the benchmark's expected documents, at the
  document level, so chunked and whole-document methods compare directly.

## Repository layout

```text
.github/                  issue and pull request templates, CI, Dependabot
docs/decisions/           one record per decision, never edited after the fact
evals/splits/             the dev and test question ids
evals/subsets/            document ids of the 50,000-document subsets
evals/results/            scores, settings and per-question results of every run: ids and numbers, no documents
evals/judge_exam/         the 50 hand-graded answers, the judges' verdicts and scores
evals/relevance_exam/     the hand reading of the decision models' surest mistakes
notebooks/                exploration and failure analysis
scripts/                  numbered pipeline steps, 00 to 25
src/enterprise_rag/       code shared by scripts and notebooks
tests/                    unit tests
compose.yaml              pgvector in Docker, pinned by digest
data/                     local only, ignored by Git: raw download, processed corpus, indexes, caches
```

## Reproduce

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), Docker for pgvector, and API keys
only for the steps you run.

```bash
git clone https://github.com/Cedric0518/Enterprise-RAG.git && cd Enterprise-RAG
uv sync                      # installs the exact versions in uv.lock
cp .env.example .env         # then fill in the keys the step needs
```

Run the scripts in order with `uv run python scripts/<script>.py`; each one documents its options
with `--help` and writes its results to `evals/results/`.

| Step | Scripts | Needs |
|---|---|---|
| D1, E1: corpus, splits | `00_download`, `01_build_corpus`, `02_split_questions` | nothing (Hugging Face download) |
| R1: BM25 | `03_build_bm25_index`, `04_run_bm25` | nothing |
| D2, R2: subsets, chunks | `05_build_subsets`, `06_build_chunks` | nothing |
| R3: dense retrieval | `07_embed_chunks`, `08_run_dense`, `09_build_subsets_v2`, `10_subset_bias` | Azure OpenAI or Cohere key |
| R4: vector stores | `docker compose up -d`, `11_load_pgvector`, `12_run_vector_db`, `13_load_pinecone` | Postgres password, Pinecone key |
| R5: hybrid | `14_run_hybrid` | nothing (reads earlier runs) |
| R6: reranking | `15_run_rerank`, `16_calibration` | Cohere key, TypeSafe key |
| G1: answers | `17_retrieve_all`, `18_refusal_threshold`, `19_generate_answers` | Cohere key, Claude (`ant auth login` or an Anthropic key) |
| G1: official evaluation | the benchmark's `metrics_based_eval`, see below | a GPT-5.4 deployment |
| G1: judge exam | `20_exam_batch`, `21_exam_score`, `22_decision_judges` | Gemini, NVIDIA and TypeSafe keys |
| G1: relevance exam | `23_relevance_exam`, `24_relevance_scores`, `25_false_yes_sheet` | Gemini, NVIDIA and TypeSafe keys |

The official evaluation runs from the benchmark's own repository, cloned next to this one, with its
own virtual environment, its own `requirements.txt` and its own `.env` (the judge's provider, model
and key). Point it at `evals/results/g1_answers_<split>_claude-sonnet-5-5.jsonl`; the reports used
here are `evals/results/g1_<split>_nocorrection.json`.

## How this repository is run

- One issue per step, one branch per issue, one pull request that closes it (`Closes #n`).
- `main` is protected: pull requests only, and the `ci-ok` check (ruff) must pass.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/), in English.
- A measurement gets its reading rule and a prediction before it runs; the test split is used once.
- A choice someone could question later gets a short record in `docs/decisions/`.
- No corpus document and no API key is ever committed: `data/` and `.env` are ignored by Git.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the details.

## Data

The corpus is [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench) by Onyx
(MIT license): a synthetic company, Redwood Inference, with 511,962 documents and 500 questions.
`scripts/00_download.py` downloads it from Hugging Face into `data/`, which Git ignores. No document
is stored in this repository, only ids and scores.

## License

MIT, see [LICENSE](LICENSE). The EnterpriseRAG-Bench dataset is MIT-licensed by Onyx; cite it as
shown in [its repository](https://github.com/onyx-dot-app/EnterpriseRAG-Bench).
