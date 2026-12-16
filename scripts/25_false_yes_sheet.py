"""Rule 5 of exam 1: before calling a "yes" wrong, read the document.

The answer key says a document is irrelevant when it is not one of the question's expected
documents. In a corpus full of near-duplicates and conflicting versions, some of those documents
may still contain the answer. This takes, for each decision model, the 10 irrelevant test pairs it
was surest about, and writes them to a Markdown sheet you fill in by hand: the question, the gold
answer and its facts, the titles of the expected documents, and the document exactly as the
models read it. The sheet does not say which model picked a pair or with what probability, and
the pairs are shuffled, so the reading cannot lean on the models. Which models picked each pair
is kept in a separate key, read only by --score.

--score reads your verdicts and counts, for each model, how many of its 10 "wrong" yes were wrong.
"""

import argparse
import json
import random
import re
from pathlib import Path

import pandas as pd

from enterprise_rag.data import load_documents, load_questions
from enterprise_rag.decision import MODELS
from enterprise_rag.rerank import candidate_texts

RESULTS = Path("evals/results")
SHEETS = Path("evals/relevance_exam")
SHEET = SHEETS / "false_yes_test.md"
KEY = SHEETS / "false_yes_test_key.json"
FENCE = "~~~~"
VERDICTS = ("yes", "part", "conflict", "no")
INTRO = """For each pair, read the document, then write one word after **Contains the answer:**

- yes: the document gives the gold answer on its own.
- part: it states at least one of the facts, not all of them.
- conflict: it answers the question, but with facts that contradict the gold answer (another
  version, an older value).
- no: it is on the subject but gives none of the facts.

Judge against the gold answer and its facts. Add a note when a case is worth quoting."""

parser = argparse.ArgumentParser()
parser.add_argument("--per-model", type=int, default=10)
parser.add_argument("--seed", type=int, default=42, help="breaks ties and shuffles the sheet")
parser.add_argument("--score", action="store_true", help="count the verdicts of the filled sheet")
args = parser.parse_args()


def build() -> None:
    if SHEET.exists():
        raise SystemExit(f"{SHEET} exists; a sheet is never rebuilt once reading has started.")
    pairs = pd.read_csv(RESULTS / "g1_relevance_exam_test_pairs.csv")
    wrong = pairs[~pairs.relevant].copy()
    wrong["tie"] = random.Random(args.seed).sample(range(len(wrong)), len(wrong))
    picked: dict[tuple[str, str], list[str]] = {}
    for model in MODELS:
        ranked = wrong.sort_values([f"p_{model}", "tie"], ascending=[False, True])
        for row in ranked.head(args.per_model).itertuples():
            picked.setdefault((row.question_id, row.doc_id), []).append(model)
    items = list(picked.items())
    random.Random(args.seed).shuffle(items)

    questions = load_questions().set_index("question_id")
    texts, _ = candidate_texts([[doc for (_, doc), _ in items]], 4000)
    expected = {doc for qid, _ in picked for doc in questions.loc[qid].expected_doc_ids}
    titles = {doc: title for doc, (title, _) in load_documents(expected).items()}

    lines = ["# Exam 1, rule 5: does the document contain the answer?", "", INTRO, ""]
    key = []
    for n, ((qid, doc), models) in enumerate(items, 1):
        q = questions.loc[qid]
        lines += [
            f"## {n}. {qid} / {doc}",
            "",
            f"**Question:** {q.question}",
            "",
            f"**Gold answer:** {q.gold_answer}",
            "",
            "**Facts:**",
            *[f"- {fact}" for fact in q.answer_facts],
            "",
            "**Expected documents:**",
            *[f"- {titles.get(d, d)}" for d in q.expected_doc_ids],
            "",
            "**Document:**",
            "",
            FENCE,
            texts[doc],
            FENCE,
            "",
            "**Contains the answer:** ",
            "",
            "**Note:** ",
            "",
        ]
        key.append({"n": n, "question_id": qid, "doc_id": doc, "models": models})
    SHEETS.mkdir(parents=True, exist_ok=True)
    SHEET.write_text("\n".join(lines))
    KEY.write_text(json.dumps(key, indent=2))
    print(f"Wrote {SHEET}: {len(items)} pairs, {args.per_model} per model, overlaps counted once")


def score() -> None:
    key = json.loads(KEY.read_text())
    found, current, inside = {}, None, False
    for line in SHEET.read_text().splitlines():
        if line == FENCE:
            inside = not inside  # a document may contain its own "## 1." headings
        elif inside:
            continue
        elif match := re.match(r"## (\d+)\. ", line):
            current = int(match.group(1))
        elif line.startswith("**Contains the answer:**") and current is not None:
            found[current] = line.split(":**", 1)[1].strip().lower()
    todo = [item["n"] for item in key if found.get(item["n"]) not in VERDICTS]
    if todo:
        raise SystemExit(f"No valid verdict ({', '.join(VERDICTS)}) yet for pairs {todo}")
    rows = []
    for model in MODELS:
        mine = [found[item["n"]] for item in key if model in item["models"]]
        rows.append({"model": model, "pairs": len(mine), **{v: mine.count(v) for v in VERDICTS}})
    table = pd.DataFrame(rows)
    table.to_csv(RESULTS / "g1_relevance_exam_false_yes_test.csv", index=False)
    print(table.to_string(index=False))


score() if args.score else build()
