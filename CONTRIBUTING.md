# Contributing

This is a one-person learning project, run the way a team would run it: every step is an issue,
every change a pull request, every questionable choice a written decision.

## Who does what

- **Cédric** owns the project: he picks the steps, runs every script on his machine, grades the
  hand-labelled batches, reviews every change, writes the commits and merges the pull requests.
- **Claude** (Anthropic's assistant) is a pair: it drafts code that Cédric reads, runs and commits,
  explains each choice, drafts decision records for him to accept or change, and checks numbers.
  It never labels the hand-graded batches: a model grading the work it helped produce would not be
  a check.

## The cycle

1. **Issue first.** Each step (`D1`, `R1`... `G1`) or experiment starts as an issue that says what
   "done" means. An experiment issue holds the question, the setup, the reading rule and a
   prediction, written before anything runs.
2. **One branch per issue**, named after it: `feat/r6-rerank`, `exp/<name>`, `docs/<name>`,
   `fix/<name>`.
3. **Small commits** in [Conventional Commits](https://www.conventionalcommits.org/), in English:
   - `feat(rerank): score candidates with Cohere Rerank 5 and Jev`
   - `fix(scripts): name dense results after their split`
   - `chore(evals): relevance exam results on test`
4. **Pull request** that ends with `Closes #n`. The `ci-ok` check (ruff lint and format) must pass.
5. **Rebase and merge**, then the branch is deleted. `main` is protected: no direct push.

## Measurements before opinions

- Every choice is measured on the 235 answerable dev questions; the 235 test questions are run
  once, at the end of a step, against a rule written before the run.
- A run writes its scores, settings and per-question results to `evals/results/`, so any number in
  a decision or a post can be traced to a file.
- Before trusting a score, read the cases behind it: failure notebooks, hand-graded batches, the
  surest mistakes of a model.
- An LLM judge or a decision model is trusted only after an exam against labels made by hand.

## Decisions

A choice someone could question later gets a record in [`docs/decisions/`](docs/decisions/README.md),
in the same pull request as the code it explains. A record is never edited after the fact; a new
one replaces it and says so.

## Secrets and data

- Keys live in `.env`, which Git ignores; [`.env.example`](.env.example) lists every variable with
  a fake value.
- No corpus document is committed: `data/` is ignored, and `evals/` holds only ids and scores.

## Local setup

```bash
uv sync                          # exact versions from uv.lock
cp .env.example .env             # fill in the keys the step needs
uv run ruff check . && uv run ruff format --check .
uv run pytest
```

The [README](README.md#reproduce) lists the scripts of each step and the keys they need.
