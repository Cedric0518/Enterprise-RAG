"""Where do a method's wrong top-ranked documents come from, and what would it score on the corpus?

A subset keeps the expected documents, the decoys of some methods, and a random sample of the
rest of the corpus (the fill). Each fill document stands for about N documents of the rest, so
counting the fill documents ranked above an expected document estimates how many documents of
the full corpus would be ranked above it.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from enterprise_rag.data import load_questions, load_split

SUBSETS = Path("evals/subsets")
CORPUS_DOCS = 511_962
DECOYS = "negatives_bm25,negatives_dense_text-embedding-3-small"

parser = argparse.ArgumentParser()
parser.add_argument("--run", required=True, help="a *_run.json file written by 04 or 08")
parser.add_argument("--subset", default="hard_v2_50k", help="the subset the run searched")
parser.add_argument("--decoys", default=DECOYS, help="decoy lists the subset was built with")
args = parser.parse_args()


def doc_ids(name: str) -> set[str]:
    """Document ids of a list of uids (a uid is '<doc_id>#<n>')."""
    return {uid.rsplit("#", 1)[0] for uid in (SUBSETS / f"{name}.txt").read_text().split()}


subset = doc_ids(args.subset)
gold = {d for ids in load_questions().expected_doc_ids for d in ids}
decoys = {name: doc_ids(name) - gold for name in args.decoys.split(",")}
all_decoys = set().union(*decoys.values())
fill = subset - gold - all_decoys
ratio = (CORPUS_DOCS - len(gold) - len(all_decoys)) / len(fill)
print(f"fill: {len(fill)} documents, each standing for about {ratio:.0f} of the rest")

run = json.loads(Path(args.run).read_text())
expected = {q.question_id: set(q.expected_doc_ids) for q in load_split("dev").itertuples()}


def origin(doc: str) -> str:
    if doc in gold:
        return "answer of another question"
    if doc in fill:
        return "random fill"
    names = [name for name, docs in decoys.items() if doc in docs]
    return " + ".join(names) if names else "outside the subset (error)"


for k in (10, 50):
    origins = Counter(
        origin(d) for qid, ranked in run.items() for d in ranked[:k] if d not in expected[qid]
    )
    wrong = sum(origins.values())
    print(f"\ntop {k}: {wrong} wrong documents over {len(run)} questions")
    for name, n in origins.most_common():
        print(f"  {name:55} {n:6}  {n / wrong:6.1%}  {n / len(run):5.2f} per question")

print("\nrecall on the subset, and estimated on the full corpus")
for k in (5, 10, 50):
    observed = estimated = 0.0
    for qid, ranked in run.items():
        fill_above = 0
        for rank, doc in enumerate(ranked, start=1):
            if doc in expected[qid]:
                observed += (rank <= k) / len(expected[qid])
                estimated += (rank + (ratio - 1) * fill_above <= k) / len(expected[qid])
            elif doc in fill:
                fill_above += 1
    print(f"  recall@{k:<3} {observed / len(run):.3f} -> {estimated / len(run):.3f}")
