"""Exam 1 for the decision models: does this document answer this question?

The answer key is the benchmark's, not mine: a document is relevant when it is one of the
question's expected documents. The pairs are what the generator really reads, the top 10 of the
G1 retrieval (Cohere Embed 5 Pro, then Cohere Rerank 5 Pro), plus every expected document the
retrieval missed, so each model meets hard decoys and hard positives.

Question and state are exactly the ones Jev answered in R6, written on December 14 before any
decision-model result: the Jev probabilities already paid for are reused, and Gemini and Nemotron
get the same input. Each answer is appended to data/decisions/ as it arrives, so a stopped run
starts again where it stopped. At the end, every model's probability for every pair goes to
evals/results/g1_relevance_exam_<split>_pairs.csv, the file 24_relevance_scores.py reads.
"""

import argparse
import json
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from enterprise_rag.data import load_split
from enterprise_rag.decision import MODEL_IDS, MODELS, PRICE_PER_MILLION, YesNo, decide
from enterprise_rag.rerank import JEV_CRITERIA, JEV_INSTRUCTIONS, candidate_texts

RESULTS = Path("evals/results")
LOGS = Path("data/decisions")
R6_JEV = Path("data/rerank/jev_jev-1.14.0_t4000.jsonl")
ANSWERS = YesNo(JEV_INSTRUCTIONS, JEV_CRITERIA["true"], JEV_CRITERIA["false"])
TOP_K = 10
MAX_DOC_TOKENS = 4000  # as in R6, so the cached Jev answers saw the same text

parser = argparse.ArgumentParser()
parser.add_argument("--split", choices=["dev", "test"], required=True)
parser.add_argument("--models", nargs="+", default=list(MODELS), choices=MODELS)
parser.add_argument("--concurrency", type=int, default=8, help="calls in flight at once")
parser.add_argument("--rpm", type=int, default=35, help="Nemotron calls a minute (free tier: 40)")
parser.add_argument("--questions", type=int, help="only a random sample of questions (seed 42)")
parser.add_argument("--limit", type=int, help="only the first N pairs, for a trial")
args = parser.parse_args()


def exam_pairs(split: str) -> pd.DataFrame:
    """One row per (question, document): rank in the top 10 (0 = missed), and the answer key."""
    questions = load_split(split)  # a question with no expected document has no relevant one
    if args.questions:
        questions = questions.sample(args.questions, random_state=42)
    retrieval = json.loads((RESULTS / f"g1_retrieval_{split}.json").read_text())
    rows = []
    for q in questions.itertuples():
        gold = set(q.expected_doc_ids)
        top = [doc for doc, _ in retrieval[q.question_id][:TOP_K]]
        for rank, doc in enumerate(top, 1):
            rows.append((q.question_id, q.question, doc, rank, doc in gold))
        for doc in sorted(gold - set(top)):
            rows.append((q.question_id, q.question, doc, 0, True))
    return pd.DataFrame(rows, columns=["question_id", "question", "doc_id", "rank", "relevant"])


def read_lines(path: Path) -> list[dict]:
    rows = []
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:  # last line cut by a crash
                continue
    return rows


def load_log(model: str, split: str) -> dict[tuple[str, str], dict]:
    """Answers already received; for Jev, also the R6 answers to the same input."""
    done = {}
    if model == "jev":
        for row in read_lines(R6_JEV):
            done[row["qid"], row["doc_id"]] = {"p_yes": row["score"], "input_tokens": None}
    for row in read_lines(LOGS / f"relevance_{model}_{split}.jsonl"):
        done[row["question_id"], row["doc_id"]] = row
    return done


class Pace:
    """At most `per_minute` calls started a minute, across all threads (None: no limit)."""

    def __init__(self, per_minute: int | None) -> None:
        self.gap = 60 / per_minute if per_minute else 0.0
        self.next = time.monotonic()
        self.lock = threading.Lock()

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            start = max(now, self.next)
            self.next = start + self.gap
        time.sleep(start - now)


def ask(model: str, pace: Pace, question: str, text: str) -> tuple[float, int | None, float]:
    pace.wait()
    decision = decide(model, f"Question: {question}\n\nDocument:\n{text}", {"answers": ANSWERS})
    return decision.yes["answers"], decision.input_tokens, decision.seconds


pairs = exam_pairs(args.split)
if args.limit:
    pairs = pairs.head(args.limit)
texts, cut = candidate_texts([pairs.doc_id.tolist()], MAX_DOC_TOKENS)
print(
    f"{args.split}: {len(pairs)} pairs from {pairs.question_id.nunique()} questions; "
    f"{pairs.relevant.sum()} relevant, {(pairs['rank'] == 0).sum()} of them missed by retrieval; "
    f"{cut} documents cut at {MAX_DOC_TOKENS:,} tokens"
)
LOGS.mkdir(parents=True, exist_ok=True)

for model in args.models:
    done = load_log(model, args.split)
    todo = [p for p in pairs.itertuples() if (p.question_id, p.doc_id) not in done]
    print(f"{model}: {len(pairs) - len(todo)} pairs already answered, {len(todo)} to ask")
    pace = Pace(args.rpm if model == "nemotron" else None)
    pool = ThreadPoolExecutor(args.concurrency)
    failed = 0
    try:
        futures = {pool.submit(ask, model, pace, p.question, texts[p.doc_id]): p for p in todo}
        with (LOGS / f"relevance_{model}_{args.split}.jsonl").open("a") as log:
            for n, future in enumerate(as_completed(futures), 1):
                p = futures[future]
                try:
                    p_yes, tokens, seconds = future.result()
                except Exception as error:
                    failed += 1
                    print(f"  {p.question_id} {p.doc_id}: {error.__class__.__name__}, skipped")
                    continue
                row = {
                    "question_id": p.question_id,
                    "doc_id": p.doc_id,
                    "model": MODEL_IDS[model],
                    "p_yes": p_yes,
                    "input_tokens": tokens,
                    "seconds": seconds,
                }
                log.write(json.dumps(row) + "\n")
                log.flush()
                done[p.question_id, p.doc_id] = row
                if n % 250 == 0:
                    print(f"  {n}/{len(todo)}")
    except KeyboardInterrupt:
        pool.shutdown(wait=False, cancel_futures=True)
        raise SystemExit(
            "Stopped. Run the same command again: it resumes where it stopped."
        ) from None
    pool.shutdown()

    answered = [done[k] for k in zip(pairs.question_id, pairs.doc_id, strict=True) if k in done]
    tokens = sum(row.get("input_tokens") or 0 for row in answered)
    seconds = [row["seconds"] for row in answered if row.get("seconds")]
    speed = f"median {statistics.median(seconds):.2f}s per call" if seconds else "all cached"
    paid = f"{tokens:,} input tokens, ~${tokens / 1e6 * PRICE_PER_MILLION[model]:.2f}"
    print(
        f"{model}: {len(answered)}/{len(pairs)} pairs answered, {failed} failed "
        f"(run again to retry them); {speed}; {paid if tokens else 'tokens not reported'}"
    )

if not args.limit:
    table = pairs.drop(columns="question")
    for model in MODELS:
        done = load_log(model, args.split)
        keys = zip(table.question_id, table.doc_id, strict=True)
        table[f"p_{model}"] = [done.get(k, {}).get("p_yes") for k in keys]
    out = RESULTS / f"g1_relevance_exam_{args.split}_pairs.csv"
    table.to_csv(out, index=False)
    print(f"Wrote {out}")
