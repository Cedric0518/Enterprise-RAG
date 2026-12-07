# 0006. Recursive chunking, kept away from BM25

- Status: Accepted
- Date: 2026-12-07

## Context

Dense retrieval (R3) turns each text into one vector of fixed size, whatever the length of the
text. The longer the text, the more topics one vector has to summarize, and the passage that
answers a question gets diluted. The final answers (G1) also need short passages rather than whole
documents.

Measured on the 50,000 documents of `hard_50k` (`notebooks/02_chunking.ipynb`, `o200k_base`
tokenizer as an approximation of each model's own tokenizer): 69 M tokens, median length from 706
tokens (HubSpot) and 805 (Slack) to 2,223 (Confluence) and 2,766 (Fireflies). Almost no document
exceeds the 8,191-token input limit of the OpenAI embedding models, but 86 to 100 % of the
documents of each source exceed 512 tokens. The reason to chunk here is dilution, not the input
limit.

The structure of the documents gives natural boundaries: blank lines between sections and
paragraphs (Confluence, Drive, GitHub, Linear, Jira, HubSpot), one line per message (Slack), one
line per speaker turn (Fireflies). Gmail has none of them: each thread is stored as a Python list
written as text, with a median of 112 escaped `\n` and no real newline. Part of Jira has the same
problem.

`src/enterprise_rag/chunking.py` first turns escaped newlines into real ones when a document has
more of the former, then splits recursively: blank line, newline, end of sentence, space, and only
as a last resort every N tokens; neighbouring pieces are merged while they fit in the budget.
`scripts/06_build_chunks.py` applies it to `hard_50k` at three budgets. No document was left
without a chunk.

BM25 on the chunks, results mapped back to documents and deduplicated, 200 hits fetched so that 50
distinct documents remain (`evals/results/r2_*`, 235 dev questions):

| Unit | Chunks | Median tokens | recall@5 | recall@10 | recall@50 | MRR@10 | semantic recall@10 |
|---|---|---|---|---|---|---|---|
| Whole document | 50,000 | 1,380 (mean) | 0.614 | 0.666 | 0.786 | 0.560 | 0.323 |
| 1,024 tokens | 90,645 | 864 | 0.584 | 0.665 | 0.805 | 0.530 | 0.290 |
| 512 tokens | 166,701 | 453 | 0.566 | 0.663 | 0.810 | 0.505 | 0.306 |
| 256 tokens | 333,645 | 217 | 0.560 | 0.633 | 0.796 | 0.517 | 0.258 |

Chunking does not help BM25. recall@10 is unchanged at 1,024 and 512 tokens (one question at
most) and loses about eight questions at 256 tokens. The top of the ranking gets worse (recall@5
down 3 to 5 points, MRR@10 down 3 to 6 points): on a whole document, BM25 adds up the evidence of
every question word found anywhere in it; once split, those words are spread over several chunks,
and a distractor chunk that concentrates a few of them can win. The depth gets slightly better
(recall@50 up 2 points at 512 tokens): a passage buried in a long document, penalized by length
normalization, can surface on its own. `semantic` questions stay low at every size: their problem
is vocabulary, not length.

## Decision

- Documents are chunked with the recursive splitter above, after escaped newlines are normalized.
- BM25 keeps indexing whole documents. Since every method is evaluated on document ids, a hybrid
  method (R5) can fuse BM25 on documents with dense retrieval on chunks.
- The chunk size for dense retrieval is not decided by BM25. R3 measures 256, 512 and 1,024 tokens
  with the cheapest dense model; the paid models then run on the best size only. 512 tokens is the
  default until then.
- No overlap between chunks for now: cuts fall on natural boundaries.

## Consequences

- The total number of tokens to embed does not depend on the chunk size (69 M for `hard_50k`), so
  comparing three sizes with a cheap model costs little. The number of vectors does: from 91 k to
  334 k, which matters for the storage limits of R4.
- A chunk loses the context of its document (a Slack reply without its thread). R3 will prefix each
  chunk with its title; heavier fixes (parent document, generated context) are left for later.
- The Python list syntax of Gmail threads (`['`, `']`) is left in the text: harmless for retrieval,
  and removing it would need a rule specific to one source.

## Options considered

- Fixed-size chunks with overlap: simplest, but cut messages and sentences in half; kept only as
  the last resort of the recursive splitter.
- One parser per source (one email, one speaker turn): more precise, but nine rules to maintain;
  the recursive splitter already falls on these boundaries since they are lines.
- Semantic chunking (cut where embeddings change): requires paying for embeddings just to split.
- LangChain text splitters: same algorithm, large dependency for 40 lines.
