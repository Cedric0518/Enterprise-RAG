# 0014. GPT-5.4 stays the judge; decision models only with a threshold measured on the task

- Status: Proposed
- Date: 2026-12-16

## Context

Decision 0013 set G1: Claude Sonnet 5.5 answers from the 10 best reranked documents, GPT-5.4 grades
through the official evaluation (no correction step), and the judge sits an exam before its grades
are trusted. The judges examined changed after 0013: Claude Opus 5.5 was not examined; the
open-weight slot went to Nemotron 3.5 Decision 8B (NVIDIA, open weights, released 2026-12-15), and
Gemini Decision 2 was added. Both are decision models like Jev: they return the probability of yes
to a typed question instead of text.

G1 results with the GPT-5.4 judge (`g1_{dev,test}_nocorrection.json`): overall score 72.8 on dev and
78.6 on test, about 75.7 on the 500 questions; correctness 79.2% and 85.2%. On dev, an answer is
correct 183 times in 212 when an expected document is among the 10 given, once in 23
otherwise. The refusal threshold (0.4249, best Cohere Rerank score) catches 1 of 10 "info not
found" questions per split; Claude itself refused all 10 on dev. Costs: about $27 of Claude
credits, about $16 of Azure.

**Judge exam** (`evals/judge_exam/`, 50 answers graded by hand before any judge, 16 incorrect;
decision models at a threshold of 0.5 fixed before):

| Judge | Wrong answers caught (TPR) | Good answers passed (TNR) | Agreement | AUC |
|---|---|---|---|---|
| GPT-5.4 | 15/16 | 25/34 | 80% | - |
| Jev 1.14 | 14/16 | 32/34 | 92% | 0.976 |
| Gemini Decision 2 | 13/16 | 31/34 | 88% | 0.954 |
| Nemotron 3.5 Decision | 6/16 | 34/34 | 80% | 0.976 |

9 of GPT-5.4's 10 disagreements with the hand labels are good answers called wrong because they
flag that another document says something else. On the 30 answers drawn at random, GPT-5.4 caught
5/5 and passed 24/25.

**Exam 1, document relevance** (`g1_relevance_exam_*`, issue "Experiment: decision models on
document relevance"): does this document answer this question, on the top 10 of the G1 retrieval
plus the expected documents it missed, with the benchmark's expected documents as the answer key.
2,421 pairs on dev, 2,441 on test; question and input of R6; thresholds chosen on dev only; test run
once.

| Test | Gemini | Nemotron | Jev |
|---|---|---|---|
| AUC (95% interval, questions resampled) | 0.891 (0.862-0.924) | 0.841 (0.804-0.880) | 0.787 (0.729-0.847) |
| Median probability of an irrelevant document | 0.10 | 0.87 | 0.71 |
| Yes in a top 10 at 0.5 (1.2 relevant on average) | 3.6 | 6.7 | 7.1 |
| Threshold chosen on dev | 0.708 | 0.9985 | 0.940 |
| TPR / TNR at the dev threshold, dev | 0.878 / 0.764 | 0.715 / 0.830 | 0.633 / 0.864 |
| TPR / TNR at the dev threshold, test | 0.826 / 0.769 | 0.660 / 0.838 | 0.601 / 0.857 |

Against the reading rule written before the run: the three AUC differences exclude zero (Gemini,
then Nemotron, then Jev); all three dev thresholds are outside 0.3-0.7, so all three scales count as
shifted, Gemini by 0.008; the dev threshold holds on test for Jev only (TPR down 5.2 points for
Gemini, 5.5 for Nemotron). Read after the fact: the drop comes from the expected documents the
retrieval missed (more of them on test, 91 against 71); on documents of the top 10, TPR at the dev
threshold moves by less than 2 points. 18% of all pairs get 0.999 or more from Nemotron; Jev returns
97 distinct values.

Rule 5, the 10 irrelevant test pairs each model was surest about, read by hand and blind to the
model: none of the 30 documents gives the gold answer; 4 state part of it, 10 answer with another
version of the facts, 16 give none of them (Nemotron: 7 of its 10). The answer key holds; a third
of the surest false yes are conflicting versions, the corpus's own trap.

## Decision

- G1 is reported with GPT-5.4 as the judge, as 0013 set. It caught 15 of 16 wrong answers; its
  weakness, calling nuanced answers wrong, lowers the score rather than inflating it, and the
  scores stay on the leaderboard's scale.
- No decision model replaces it for now. Jev agreed with the hand labels more often (92% against
  80%), but on 16 incorrect answers, and the ranking of decision models changes with the task. A
  switch needs a larger hand-graded batch.
- A decision model is never used with 0.5 as its threshold. Its threshold is chosen on labelled
  data of the same task and checked on data it was not chosen on. For document relevance on this
  corpus, Gemini Decision 2 is the one to use.
- The refusal threshold of 0013 stays: it changes no score and refuses only questions answered
  wrong anyway.

## Consequences

- A decision model's probability is read as a rank, not as a chance, until it is calibrated on the
  task. Nemotron's useful range on relevance is 0.9985 to 1; a threshold that narrow can move with
  the next model version, so it has to be measured again with each version.
- Comparing judges costs hand labels, not money: exam 1 cost under $1 (Gemini about $0.90 at list
  price, Jev about $0.20, Nemotron free at 40 requests a minute, about 70 minutes per split).
- Every relevance label of this benchmark that comes from "expected documents" undercounts
  documents giving another version of the answer; a judge that says yes to them is not plainly
  wrong.

## Options considered

- Switch the G1 judge to Jev: cheaper and closer to the hand labels on 50 answers, but 16 incorrect
  answers are too few to decide, and the scores would leave the leaderboard's scale.
- Use Nemotron's threshold from the judge exam: it would be chosen and judged on the same 50
  answers, so it would prove nothing.
- Run the official correction step: closer to the leaderboard, but it re-reads every document with
  a three-vote consensus, estimated $60 to $150 for a change that does not affect the comparison of
  judges.
