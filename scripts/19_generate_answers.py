"""Answer every question of a split with Claude, from its best reranked documents (G1).

Writes two answer files in the benchmark's format (question_id, answer, document_ids): one that
answers every question, and a "gated" copy where the refusal threshold set on dev
(18_refusal_threshold.py) replaces the answer with a refusal. Each answer is appended as soon as it
arrives, so an interrupted run starts again where it stopped and never pays twice.
"""

import argparse
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import anthropic
import pandas as pd

from enterprise_rag.data import load_documents, load_split
from enterprise_rag.generation import REFUSAL, answer_text, build_prompt

OUT = Path("evals/results")
PRICE_PER_MILLION = {  # input, output
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-opus-5-5": (4.0, 20.0),
    "claude-haiku-5-5": (0.10, 0.50),
}

parser = argparse.ArgumentParser()
parser.add_argument("--split", required=True, choices=["dev", "test"], help="question split")
parser.add_argument("--model", default="claude-sonnet-5-5", help="Claude model id")
parser.add_argument("--effort", default="medium", help="how much the model thinks")
parser.add_argument("--top-k", type=int, default=10, help="reranked documents given to the model")
parser.add_argument("--max-tokens", type=int, default=8000, help="thinking plus answer")
parser.add_argument("--concurrency", type=int, default=4, help="questions in flight at once")
parser.add_argument("--limit", type=int, help="only the first N questions, to try things out")
args = parser.parse_args()

questions = load_split(args.split, answerable_only=False)
if args.limit:
    questions = questions.head(args.limit)
retrieval = json.loads((OUT / f"g1_retrieval_{args.split}.json").read_text())
top = {qid: [doc for doc, _score in retrieval[qid][: args.top_k]] for qid in questions.question_id}
documents = load_documents(doc for docs in top.values() for doc in docs)

name = f"g1_answers_{args.split}_{args.model}"
raw_path = OUT / f"{name}.jsonl"
done = set()
if raw_path.exists():
    done = {json.loads(line)["question_id"] for line in raw_path.read_text().splitlines() if line}
todo = [q for q in questions.itertuples() if q.question_id not in done]
print(f"{len(questions)} questions, {len(todo)} still to answer")

client = anthropic.Anthropic(max_retries=10)  # finds the ant CLI sign-in by itself
lock = threading.Lock()


def answer(q) -> None:
    start = time.perf_counter()
    response = client.messages.create(
        model=args.model,
        max_tokens=args.max_tokens,
        output_config={"effort": args.effort},
        messages=[
            {"role": "user", "content": build_prompt(q.question, top[q.question_id], documents)}
        ],
    )
    row = {
        "question_id": q.question_id,
        "answer": answer_text(response),
        "document_ids": top[q.question_id],
        "model": response.model,
        "stop_reason": response.stop_reason,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "seconds": round(time.perf_counter() - start, 1),
    }
    with lock, raw_path.open("a") as f:
        f.write(json.dumps(row) + "\n")


failed = 0
with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
    futures = [pool.submit(answer, q) for q in todo]
    for i, future in enumerate(as_completed(futures), start=1):
        try:
            future.result()
        except anthropic.APIError as error:
            failed += 1
            print(f"failed: {error}")
        if i % 25 == 0:
            print(f"{i}/{len(todo)} questions")

wanted = set(questions.question_id)
rows = [json.loads(line) for line in raw_path.read_text().splitlines() if line]
rows = [row for row in rows if row["question_id"] in wanted]
tokens_in = sum(row["input_tokens"] for row in rows)
tokens_out = sum(row["output_tokens"] for row in rows)
price_in, price_out = PRICE_PER_MILLION.get(args.model, (0.0, 0.0))
cost = tokens_in / 1e6 * price_in + tokens_out / 1e6 * price_out
cut = sum(row["stop_reason"] == "max_tokens" for row in rows)
print(f"{len(rows)} answers ({failed} failed in this run, {cut} cut at --max-tokens)")
print(f"{tokens_in:,} input and {tokens_out:,} output tokens, about ${cost:.2f} in total")

# The gated copy: same answers, except a refusal where the best reranker score is below the
# threshold set on dev. The retrieved documents are kept, so document recall is unchanged.
threshold = float(pd.read_csv(OUT / "g1_refusal_threshold.csv").threshold.iloc[0])
gated, refused = [], 0
for row in rows:
    if retrieval[row["question_id"]][0][1] < threshold:
        row = {**row, "answer": REFUSAL}
        refused += 1
    gated.append(row)
(OUT / f"{name}_gated.jsonl").write_text("".join(json.dumps(row) + "\n" for row in gated))
print(f"Gated copy: {refused} answers replaced by a refusal (threshold {threshold:.4f})")
