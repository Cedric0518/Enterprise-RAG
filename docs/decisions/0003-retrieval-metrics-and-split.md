# 0003. Retrieval metrics and dev/test split

- Status: Accepted
- Date: 2026-12-05

## Context

Steps R1 to R6 compare retrieval methods (BM25, embeddings, hybrid search, reranking). They need
one measure, fixed before any method exists, and a way to tune settings without grading the system
on the questions used to tune it. Each question lists its expected documents by `doc_id`; 30
questions (20 `info_not_found`, 10 `high_level`) expect none, and `qst_0413` lists the same
`doc_id` twice.

## Decision

- Retrieval is scored on `doc_id` with recall@5, recall@10, recall@50 and MRR@10
  (`src/enterprise_rag/metrics.py`, unit-tested on hand-computed cases).
- Ranked lists are deduplicated by `doc_id` before scoring, keeping the first occurrence; expected
  lists are treated as sets.
- The 30 questions without an expected document are left out of retrieval metrics and used in G1
  to test refusals.
- The 500 questions are split 50/50 into dev and test, stratified by `question_type`, with seed 42
  (`scripts/02_split_questions.py`). The ids are committed in `evals/splits/`.
- Every setting is tuned on dev. The test split is run once, on the final configuration of each
  milestone, and reported as is.

## Consequences

- Every method is compared on the same scale, on the same 250 dev questions.
- recall@10 matches what an answering model typically reads; recall@50 is the candidate pool a
  reranker sees in R6; MRR@10 rewards putting the first right document at the top.
- Small question types are thin on each side (5 `high_level`, 10 `conflicting_info`): results per
  type are read as indications, not as precise numbers.
- Retrieval scores say nothing about answer quality; that is measured separately in G1.

## Options considered

- nDCG: rewards graded relevance, but the benchmark gives only binary relevance (expected or not),
  so it adds little over recall and MRR here.
- Tune and report on all 500 questions: simpler, but every tuned setting would inflate the score.
- A random split without stratification: the small question types could end up mostly on one side.
- Cross-validation: more robust, but each paid run (R3, R6) would be repeated several times.
