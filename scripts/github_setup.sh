#!/usr/bin/env bash
# One-time GitHub setup: repository settings, the issues of the plan, and the rules that protect main.
#
# Run from the repository root, after the first push:
#   bash scripts/github_setup.sh
#
# Safe to re-run: existing issues (same title) and the existing ruleset are skipped.
set -euo pipefail

REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo "Repository: $REPO"

# 1. Settings: issues on, wiki off, rebase or squash merges only, branches deleted after merge.
gh repo edit "$REPO" \
  --enable-issues --enable-wiki=false \
  --enable-rebase-merge --enable-squash-merge --enable-merge-commit=false \
  --delete-branch-on-merge > /dev/null
echo "settings: done"

# 2. Issues of the plan, created in order so they get numbers #1 to #10.
EXISTING=$(gh issue list --repo "$REPO" --state all --limit 100 --json title -q '.[].title')

issue() {  # issue "<title>"  (body on stdin)
  local title=$1 body url
  body=$(cat)
  if grep -qxF "$title" <<< "$EXISTING"; then
    echo "issue exists: $title"
    return
  fi
  url=$(gh issue create --repo "$REPO" --title "$title" --assignee "@me" --body "$body")
  echo "issue created: $url"
}

issue "D1: Corpus and exploration" <<'EOF'
## Goal
All 511,962 documents in one Parquet file with a unique key, and a first look at each source.

## Done when
- [ ] `uv run python scripts/01_build_corpus.py` prints 511962 rows, 511962 unique uid, 511958 unique doc_id
- [ ] Every expected document of the questions is found in the corpus (notebook output)
- [ ] A decision record on the data source and the primary key
EOF

issue "E1: Evaluation harness and dev/test split" <<'EOF'
## Goal
Score any ranked list of documents against the expected ones, and freeze a split so tuning never
touches the questions used for final results.

## Done when
- [ ] recall@k and MRR implemented, with unit tests on hand-computed cases (`uv run pytest`)
- [ ] Question ids of the dev and test splits committed in `evals/splits/`
- [ ] A decision record on the k values and the split
EOF

issue "R1: BM25 baseline on the full corpus" <<'EOF'
## Goal
A keyword baseline on all 512k documents: the reference every later step must beat.

## Done when
- [ ] Report in `evals/results/`: recall@k and MRR on dev, per question type, with commit and settings
- [ ] Measured: do field headers such as `description:` hurt BM25?
- [ ] A decision record on the indexed fields and the tokenizer
EOF

issue "D2: Retrieval subset with hard negatives" <<'EOF'
## Goal
A subset of about 50k documents that keeps the hard cases, so paid experiments stay affordable.

## Done when
- [ ] Subset ids committed, with its size and composition
- [ ] BM25 score gap between the subset and the full corpus measured
- [ ] A decision record on the size and where the hard negatives come from
EOF

issue "R2: Chunking" <<'EOF'
## Goal
Decide whether documents need chunking at all, and how, per source.

## Done when
- [ ] Whole documents compared with at least two chunking strategies on dev
- [ ] Chunk hits mapped back to document ids for scoring
- [ ] A decision record
EOF

issue "R3: Dense retrieval with Cohere Embed 5" <<'EOF'
## Goal
Dense retrieval on the subset, with the real cost measured.

## Done when
- [ ] Embed 5 Pro, Fast, and mixed (index with Pro, query with Fast) compared on dev
- [ ] Vectors saved on disk with the model and settings; tokens and cost reported
- [ ] A decision record on the model
EOF

issue "R4: Vector stores, Pinecone and pgvector" <<'EOF'
## Goal
Load the same vectors in both stores and measure what the database changes, not the embeddings.

## Done when
- [ ] Recall against exact search, p50 and p95 latency, and filtering by source compared
- [ ] Index settings recorded in the report
- [ ] A decision record
EOF

issue "R5: Hybrid search" <<'EOF'
## Goal
Combine BM25 and dense rankings and measure what the fusion adds per question type.

## Done when
- [ ] Reciprocal rank fusion and weighted fusion compared on dev
- [ ] A decision record on the fusion and its weights
EOF

issue "R6: Reranking, Cohere Rerank 5 and Jev" <<'EOF'
## Goal
Rerank the top candidates with both rerankers, and check whether their scores are calibrated.

## Done when
- [ ] Recall, MRR, cost and latency per reranker on dev
- [ ] Calibration: share of relevant documents per score bucket
- [ ] Best retrieval configuration run once on the test split, report committed
EOF

issue "G1: Answers, refusal and official evaluation" <<'EOF'
## Goal
Answer from the best retrieval setup, refuse when nothing relevant is found, and score the answers
with the benchmark's official evaluation.

## Done when
- [ ] Refusal threshold set on dev, checked on the 30 questions without an expected document
- [ ] Official evaluation results committed, with the judge model and the cost
EOF

# 3. Rules for main: pull requests only, linear history, the ci-ok check must pass.
RULESETS=$(gh api "repos/$REPO/rulesets" -q '.[].name')
if grep -qxF "main" <<< "$RULESETS"; then
  echo "ruleset: exists"
else
  gh api -X POST "repos/$REPO/rulesets" --input - > /dev/null <<'JSON'
{
  "name": "main",
  "target": "branch",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "bypass_actors": [],
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "required_linear_history"},
    {"type": "pull_request", "parameters": {
      "required_approving_review_count": 0,
      "dismiss_stale_reviews_on_push": false,
      "require_code_owner_review": false,
      "require_last_push_approval": false,
      "required_review_thread_resolution": true
    }},
    {"type": "required_status_checks", "parameters": {
      "strict_required_status_checks_policy": false,
      "required_status_checks": [{"context": "ci-ok"}]
    }}
  ]
}
JSON
  echo "ruleset: created (main now accepts pull requests only)"
fi

echo "Done."
