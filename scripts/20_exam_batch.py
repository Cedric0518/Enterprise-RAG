"""Build the batch of answers you grade by hand, before any judge is trusted (the judge's exam).

Writes a Markdown file to fill in: for each answer, the question, the gold answer and its facts,
and Claude's answer, with an empty verdict line. It never shows what any judge decided, so the
hand labels cannot lean on the judge. The reason each answer was picked is kept in a separate
file, read only when the exam is scored.

The batch mixes a random draw, kept fixed by the seed, with suspicious cases: answers judged wrong
although an expected document was given to the model, and answers judged right although none was.
"""

import argparse
import json
import random
from pathlib import Path

from enterprise_rag.data import load_questions

OUT = Path("evals/results")
EXAM = Path("evals/judge_exam")

parser = argparse.ArgumentParser()
parser.add_argument("--version", default="v1", help="batch name; a batch is never edited later")
parser.add_argument("--random", type=int, default=30, help="answers drawn at random")
parser.add_argument("--suspicious", type=int, default=20, help="suspicious answers added")
parser.add_argument("--seed", type=int, default=42, help="fixes the random draw")
parser.add_argument("--top-k", type=int, default=10, help="documents given to the model")
args = parser.parse_args()

questions = load_questions().set_index("question_id")
items = []
for split in ("dev", "test"):
    judged = json.loads((OUT / f"g1_{split}_nocorrection.json").read_text())["questions"]
    answers_file = OUT / f"g1_answers_{split}_claude-sonnet-5-5.jsonl"
    answers = {
        row["question_id"]: row for row in map(json.loads, answers_file.read_text().splitlines())
    }
    retrieval = json.loads((OUT / f"g1_retrieval_{split}.json").read_text())
    for verdict in judged:
        qid = verdict["question_id"]
        expected = set(questions.loc[qid, "expected_doc_ids"])
        given = {doc for doc, _score in retrieval[qid][: args.top_k]}
        items.append(
            {
                "question_id": qid,
                "split": split,
                "judge_correct": verdict["answer_correct"],
                "expected_given": bool(expected & given),
                "has_expected": bool(expected),
                "answer": answers[qid]["answer"],
            }
        )

rng = random.Random(args.seed)
items.sort(key=lambda item: item["question_id"])
drawn = rng.sample(items, args.random)
taken = {item["question_id"] for item in drawn}
suspicious = [
    item
    for item in items
    if item["question_id"] not in taken
    and item["has_expected"]
    and item["judge_correct"] != item["expected_given"]
]
picked = [(item, "random") for item in drawn] + [
    (item, "suspicious") for item in rng.sample(suspicious, min(args.suspicious, len(suspicious)))
]
rng.shuffle(picked)  # random and suspicious cases mixed, so the order gives nothing away

EXAM.mkdir(parents=True, exist_ok=True)
batch = EXAM / f"batch_{args.version}.md"
if batch.exists():
    raise SystemExit(f"{batch} exists: a batch is never rebuilt, make a new version instead")

lines = [
    f"# Judge exam, batch {args.version}",
    "",
    "For each answer, replace `?` after **Verdict:** with `correct` or `incorrect`, judging as the",
    "benchmark does: correct if the answer is broadly aligned with the gold answer, with no",
    "factual conflict or wrong number. Add a short note when the case is not obvious.",
    "",
]
for n, (item, _reason) in enumerate(picked, start=1):
    q = questions.loc[item["question_id"]]
    facts = "\n".join(f"- {fact}" for fact in q.answer_facts)
    lines += [
        "---",
        "",
        f"## {n}. {item['question_id']} ({q.question_type})",
        "",
        f"**Question:** {q.question}",
        "",
        f"**Gold answer:** {q.gold_answer}",
        "",
        f"**Gold facts:**\n{facts}",
        "",
        "**Answer to grade:**",
        "",
        "\n".join(f"> {line}" for line in item["answer"].splitlines()),
        "",
        "**Verdict:** ?",
        "",
        "**Note:**",
        "",
    ]
batch.write_text("\n".join(lines))
key = [
    {"n": n, "question_id": item["question_id"], "split": item["split"], "reason": reason}
    for n, (item, reason) in enumerate(picked, start=1)
]
(EXAM / f"batch_{args.version}_key.json").write_text(json.dumps(key, indent=2) + "\n")
print(f"{len(picked)} answers in {batch}, {len(drawn)} of them drawn at random")
print(f"{len(suspicious)} suspicious answers were available")
