"""Score judges against the hand-graded batch: which failures they catch, which good answers pass.

The hand verdicts in evals/judge_exam/batch_<version>.md are the truth. For each judge:
- TPR (true positive rate): share of the answers graded incorrect by hand that the judge also
  calls incorrect. A judge with a low TPR lets bad answers through.
- TNR (true negative rate): share of the answers graded correct by hand that the judge also calls
  correct. A judge with a low TNR fails good answers.
The official GPT-5.4 verdicts come from the benchmark's evaluation; any other judge is read from
evals/judge_exam/verdicts_<judge>_<version>.json ({question_id: true or false}).
"""

import argparse
import json
import re
from pathlib import Path

import pandas as pd

OUT = Path("evals/results")
EXAM = Path("evals/judge_exam")
OFFICIAL = "gpt-5.4"

parser = argparse.ArgumentParser()
parser.add_argument("--version", default="v1", help="batch name")
parser.add_argument("--judges", nargs="+", default=[OFFICIAL], help="judges to score")
args = parser.parse_args()

# The hand verdicts: "## n. qst_xxxx (type)" headers, each followed by a "**Verdict:**" line.
text = (EXAM / f"batch_{args.version}.md").read_text()
heads = re.findall(r"^## (\d+)\. (qst_\d+) ", text, flags=re.M)
verdicts = re.findall(r"^\*\*Verdict:\*\*\s*(\S+)", text, flags=re.M)
if len(heads) != len(verdicts):
    raise SystemExit(f"{len(heads)} answers but {len(verdicts)} verdict lines")
hand = {}
for (_n, qid), verdict in zip(heads, verdicts, strict=True):
    if verdict not in ("correct", "incorrect"):
        raise SystemExit(f"{qid}: verdict is '{verdict}', expected correct or incorrect")
    hand[qid] = verdict == "correct"
reason = {
    row["question_id"]: row["reason"]
    for row in json.loads((EXAM / f"batch_{args.version}_key.json").read_text())
}


def judge_verdicts(judge: str) -> dict[str, bool]:
    if judge == OFFICIAL:
        found = {}
        for split in ("dev", "test"):
            results = json.loads((OUT / f"g1_{split}_nocorrection.json").read_text())
            found |= {q["question_id"]: q["answer_correct"] for q in results["questions"]}
        return found
    return json.loads((EXAM / f"verdicts_{judge}_{args.version}.json").read_text())


rows, disagreements = [], []
for judge in args.judges:
    said = judge_verdicts(judge)
    for subset in ("all", "random"):
        qids = [q for q in hand if subset == "all" or reason[q] == "random"]
        bad = [q for q in qids if not hand[q]]
        good = [q for q in qids if hand[q]]
        caught = sum(not said[q] for q in bad)
        passed = sum(said[q] for q in good)
        rows.append(
            {
                "judge": judge,
                "answers": subset,
                "n": len(qids),
                "incorrect_by_hand": len(bad),
                "TPR": round(caught / len(bad), 3) if bad else None,
                "TNR": round(passed / len(good), 3) if good else None,
                "agreement": round(sum(said[q] == hand[q] for q in qids) / len(qids), 3),
            }
        )
    disagreements += [
        {
            "judge": judge,
            "question_id": q,
            "hand": hand[q],
            "judge_says": said[q],
            "picked": reason[q],
        }
        for q in hand
        if said[q] != hand[q]
    ]

report = pd.DataFrame(rows)
print(report.to_string(index=False))
print(f"\n{len(disagreements)} disagreements:")
print(pd.DataFrame(disagreements).to_string(index=False))
report.to_csv(EXAM / f"scores_{args.version}.csv", index=False)
pd.DataFrame(disagreements).to_csv(EXAM / f"disagreements_{args.version}.csv", index=False)
