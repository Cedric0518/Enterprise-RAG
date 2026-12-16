# Decisions

One record per choice someone could question later: the context, what was decided, what it
costs, and the options left aside. A decision is never edited after the fact; a new record
replaces it and says so.

| # | Decision | Status |
|---|---|---|
| [0001](0001-enterprise-rag-bench-as-corpus.md) | EnterpriseRAG-Bench as the corpus | Accepted |
| [0002](0002-corpus-format-and-primary-key.md) | Corpus format and primary key | Accepted |
| [0003](0003-retrieval-metrics-and-split.md) | Retrieval metrics and dev/test split | Accepted |
| [0004](0004-bm25-baseline.md) | BM25 baseline with Tantivy | Accepted |
| [0005](0005-retrieval-subset-with-hard-negatives.md) | Retrieval subset with hard negatives | Replaced by 0008 |
| [0006](0006-chunking.md) | Recursive chunking, kept away from BM25 | Accepted |
| [0007](0007-dense-chunk-size.md) | Chunks of 512 tokens for dense retrieval | Accepted |
| [0008](0008-retrieval-subset-v2.md) | Retrieval subset v2: hard negatives from BM25 and from a dense model | Accepted |
| [0009](0009-cohere-embed-5-and-subset-bias-estimate.md) | Cohere Embed 5 Pro for dense retrieval, with a full-corpus estimate of the subset bias | Accepted |
| [0010](0010-vector-databases.md) | Vector databases: pgvector and Pinecone both match exact search | Accepted |
| [0011](0011-hybrid-search.md) | Hybrid search: reciprocal rank fusion does not beat Cohere Embed 5 alone | Accepted |
| [0012](0012-reranking.md) | Reranking: Cohere Rerank 5 Pro over the top 50 of Cohere Embed 5 | Accepted |
| [0013](0013-answer-generation-and-judge.md) | Answers by Claude Sonnet 5.5, graded by GPT-5.4 after an exam | Accepted |
| [0014](0014-judge-exam-and-decision-models.md) | GPT-5.4 stays the judge; decision models only with a threshold measured on the task | Accepted |

New record: copy [`0000-template.md`](0000-template.md), take the next number, open a pull request.
