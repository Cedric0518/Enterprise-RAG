# 0013. Answers by Claude Sonnet 5.5, graded by GPT-5.4 after an exam

- Status: Proposed
- Date: 2026-12-15

## Context

G1 turns retrieval into answers and scores them with the benchmark's official evaluation
(github.com/onyx-dot-app/EnterpriseRAG-Bench, `metrics_based_eval`). Each answer is graded by an
LLM judge: correctness (binary, against the gold answer) and completeness (share of the gold
`answer_facts` the answer contains). The official leaderboard uses GPT-5.4 with medium reasoning as
the judge, and its baseline systems also generate with GPT-5.4.

Two budgets are available: Azure (pay as you go, real money) and $100 of monthly Claude API credits
included in a Claude Max plan, which expire at the end of each billing cycle.

The retrieval pipeline is fixed by decision 0012: Cohere Embed 5 Pro, top 50, Cohere Rerank 5 Pro,
on `hard_v2_50k`.

## Decision

- The judge is GPT-5.4, medium reasoning, through the official evaluation code, on Azure. The judge
  is the measuring instrument: keeping the official one keeps the scale of the leaderboard.
- The generator is Claude Sonnet 5.5, paid with the Claude API credits, given the 10 best reranked
  documents and the official answer prompt of the benchmark (`vector_search_answer_gen.py`). The
  generator is part of the system under test, so it may differ from the leaderboard's; a generator
  from another model family than the judge also avoids a judge favouring answers that resemble its
  own.
- All 500 questions are answered, including the 30 without an expected document; a refusal
  threshold on the best Cohere Rerank score, set on dev, answers "not found" for the clearest
  cases.
- Before the judge grades the full run, it sits an exam: about 50 answers graded by hand, fixed
  before any judge sees them, against which several judges are measured (true positive rate on bad
  answers, true negative rate on good ones): GPT-5.4, Claude Opus 5.5, an open-weight model and Jev.

## Consequences

- Real money is spent mainly on the judge (estimated $40 to $60 on Azure); generation costs about
  $20 of Claude credits. Every run starts with 10 questions to measure the real cost.
- Scores use the leaderboard's judge but not its generator nor its full corpus (decision 0008); they
  are reported as such, not as a leaderboard entry.
- If a cheaper judge passes the exam as well as GPT-5.4 and agrees with it, a later decision can
  switch to it with that evidence.

## Options considered

- GPT-5.4 to generate and Claude to judge: same generator as the leaderboard, but a non-official
  judge, so the scores lose their scale.
- Claude for both: no Azure cost, but a non-official judge grading answers of its own family.
- Claude Opus 5.5 to generate: about twice the cost of Sonnet 5.5 for a task that is mostly reading
  and summarising the documents provided.
- Claude Haiku 5.5 to generate: about $1, but weaker on questions that combine several documents or
  conflicting versions.
- A smaller run (250 questions, GPT-5.4 mini, no correction step): about $25 cheaper, rejected to
  run the evaluation in full.
