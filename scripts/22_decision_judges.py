"""Put the decision models through the judge's exam: is each answer of the hand-graded batch right?

Each model gets the same state (query, gold answer, candidate answer) and the same yes/no question,
written before any result from the benchmark's own correctness rubric. A probability of yes of 0.5
or more counts as "correct". Verdicts go to evals/judge_exam/verdicts_<model>_<version>.json, the
file 21_exam_score.py reads, and every call is logged with its probability, tokens and time.

--smoke first asks each model five questions whose answers are known, to check the connection.
"""

import argparse
import json
import statistics
from pathlib import Path

from enterprise_rag.data import load_questions
from enterprise_rag.decision import MODEL_IDS, MODELS, PRICE_PER_MILLION, YesNo, decide

OUT = Path("evals/results")
EXAM = Path("evals/judge_exam")
ALIGNED = YesNo(
    instructions="Is the candidate answer aligned with the gold answer for this query?",
    true=(
        "It addresses the core of the query without conflicting with the gold answer, and any "
        "quantity found in both matches. Missing minor details, extra relevant information and "
        "differences of style are fine."
    ),
    false=(
        "It conflicts with the gold answer, states a different quantity, or leaves out something "
        "critical that the query asks for."
    ),
)
SMOKE = [  # (state, question, expected answer)
    ("The invoice total is $120.", "Is the invoice total above $100?", True),
    ("The meeting was moved from Monday to Friday.", "Is the meeting on Monday?", False),
    ("Paris is the capital of France.", "Does the text say Lyon is the capital of France?", False),
    ("The deploy failed because the disk was full.", "Did the deploy fail?", True),
    ("Contractor access expires after 30 days.", "Does contractor access last 90 days?", False),
]

parser = argparse.ArgumentParser()
parser.add_argument("--models", nargs="+", default=list(MODELS), choices=MODELS)
parser.add_argument("--version", default="v1", help="hand-graded batch to judge")
parser.add_argument("--smoke", action="store_true", help="only the five known-answer checks")
args = parser.parse_args()


def state_for(query: str, gold: str, answer: str) -> str:
    return f"Query:\n{query}\n\nGold answer:\n{gold}\n\nCandidate answer:\n{answer}"


if args.smoke:
    for model in args.models:
        right = 0
        for state, question, expected in SMOKE:
            asked = YesNo(question, "Yes, the text says so.", "No, the text does not say so.")
            decision = decide(model, state, {"q": asked})
            p = decision.yes["q"]
            right += (p >= 0.5) == expected
            print(f"{model}: P(yes)={p:.3f} expected {expected}  ({decision.seconds:.2f}s)")
        print(f"{model}: {right}/{len(SMOKE)} right\n")
    raise SystemExit

questions = load_questions().set_index("question_id")
key = json.loads((EXAM / f"batch_{args.version}_key.json").read_text())
answers = {}
for split in ("dev", "test"):
    path = OUT / f"g1_answers_{split}_claude-sonnet-5-5.jsonl"
    answers |= {row["question_id"]: row["answer"] for row in map(json.loads, path.open())}

for model in args.models:
    log = EXAM / f"decisions_{model}_{args.version}.jsonl"
    done = {}
    if log.exists():
        done = {row["question_id"]: row for row in map(json.loads, log.open())}
    for item in key:
        qid = item["question_id"]
        if qid in done:
            continue
        q = questions.loc[qid]
        decision = decide(model, state_for(q.question, q.gold_answer, answers[qid]), {"a": ALIGNED})
        row = {
            "question_id": qid,
            "model": MODEL_IDS[model],
            "p_correct": decision.yes["a"],
            "input_tokens": decision.input_tokens,
            "seconds": decision.seconds,
        }
        with log.open("a") as f:
            f.write(json.dumps(row) + "\n")
        done[qid] = row
    rows = [done[item["question_id"]] for item in key]
    verdicts = {row["question_id"]: row["p_correct"] >= 0.5 for row in rows}
    (EXAM / f"verdicts_{model}_{args.version}.json").write_text(json.dumps(verdicts, indent=2))
    tokens = [row["input_tokens"] for row in rows if row["input_tokens"]]
    seconds = [row["seconds"] for row in rows]
    cost = sum(tokens) / 1e6 * PRICE_PER_MILLION[model]
    print(
        f"{model}: {sum(verdicts.values())}/{len(rows)} called correct; median "
        f"{statistics.median(seconds):.2f}s per call; {sum(tokens):,} input tokens, ~${cost:.3f}"
    )
