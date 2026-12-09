# 0008. Retrieval subset v2: hard negatives from BM25 and from a dense model

- Status: Accepted
- Date: 2026-12-09
- Replaces: the choice of `hard_50k` in 0005, for every method

## Context

Decision 0005 chose `hard_50k`: the 723 expected documents, the 20,352 documents BM25 ranks in its
top 50 for any of the 500 questions on the full corpus, and random documents up to 50,000. It
stayed within 0.012 of the full corpus for BM25, and noted a limit: its traps were chosen by
BM25, so it might flatter dense methods. The planned check had a reading rule fixed in advance: a
gap of 0.02 or less in recall@10 accepts the subset for dense methods.

The check: `text-embedding-3-small`, 512-token chunks, embedded over the whole corpus (1,506,313
chunks, 151 shards, $11.90 estimated before running, about 20 hours on a second machine).

| `text-embedding-3-small`, 512 tokens | recall@5 | recall@10 | recall@50 | MRR@10 | semantic @10 |
|---|---|---|---|---|---|
| `hard_50k` | 0.553 | 0.622 | 0.759 | 0.518 | 0.339 |
| Full corpus | 0.505 | 0.549 | 0.653 | 0.465 | 0.274 |

The gap is 0.073 (about seventeen questions), far beyond the rule: `hard_50k` flatters dense
retrieval. Reading the same check from the other side, BM25 and the dense model are fooled by
different documents: of their top-50 traps on the full corpus (20,352 for BM25, 20,570 for the
dense model), only 5,133 are shared.

`scripts/09_build_subsets_v2.py` builds a second version with both kinds of traps: the same
expected documents and BM25 negatives as 0005, plus the first 50 distinct documents the dense model
ranks for each of the 500 questions on the full corpus (35,789 negatives in all), then random
documents from one shuffled list (seed 42), so that the 50,000-document subset is included in the
100,000 one. Since the full-corpus vectors cover every document, `scripts/08_run_dense.py --vectors
all` evaluates any subset at no cost by keeping only its chunks; on `hard_50k` it gives back 0.622,
the same as `hard_50k`'s own vectors.

| `text-embedding-3-small`, 512 tokens | Chunks | recall@10 | recall@50 | MRR@10 |
|---|---|---|---|---|
| Full corpus | 1,506,313 | 0.549 | 0.653 | 0.465 |
| `hard_v2_50k` | 176,201 | 0.549 | 0.653 | 0.465 |
| `hard_v2_100k` | 320,638 | 0.549 | 0.653 | 0.465 |

The rule fixed before these results was to keep the smallest subset within 0.02 of the full corpus.

## Decision

- Every later step that runs on a subset uses `hard_v2_50k`, and compares methods on it.
- `hard_50k` and `random_50k` stay in the repository as the evidence behind 0005 and this record.

## Consequences

- The identical scores are guaranteed by construction, not a lucky outcome: `hard_v2_50k` contains
  the top 50 documents of both BM25 and this dense model for every question, so neither of them can
  rank differently within its top 50. The check proves the code and the subset for these two
  methods, nothing more.
- A third model (Cohere Embed v5, a reranker) has traps of its own, partly shared with the dense
  model. Its score on `hard_v2_50k` may still be optimistic, by an unknown amount.
- To estimate that remaining bias at no cost: the random fill (13,488 documents) samples about one
  document in 35 of the rest of the corpus. When a new method runs on `hard_v2_50k`, the share of
  its top-ranked documents that come from the random fill, scaled by about 35, indicates how many
  similar decoys it would meet on the full corpus. Few fill documents in its top 50 means a small
  bias.
- Absolute dense numbers measured on `hard_50k` (decision 0007, R3 notebooks) are about 7 points
  too high; comparisons between chunk sizes on that collection remain valid in direction.

## Options considered

- Keep `hard_50k` and report the gap: simple, but each new dense model would carry an unknown,
  probably large bias.
- `hard_v2_100k`: same score for the two known methods, and its larger random fill (about one
  document in 7.5) would catch more of a third model's traps, but it doubles the cost of every paid
  run and the vectors to store in R4.
- Run every paid model on the full corpus: no bias, but about $50 to $75 per Cohere run.
