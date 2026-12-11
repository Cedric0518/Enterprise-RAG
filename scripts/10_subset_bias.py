"""Where do a method's wrong top-ranked documents come from in a subset?"""

import argparse
import json
from collections import Counter
from pathlib import Path

from enterprise_rag.data import load_questions, load_split

SUBSETS = Path("evals/subsets")
CORPUS_DOCS = 511_962

parser = argparse.ArgumentParser()
parser.add_argument("--run", required=True, help="a *_run.json file written by 04 or 08")
parser.add_argument("--subset", default="hard_v2_50k", help="the subset the run searched")
args = parser.parse_args()


def doc_ids(name: str) -> set[str]:
    """Document ids of a list of uids (a uid is '<doc_id>#<n>')."""
    return {uid.rsplit("#", 1)[0] for uid in (SUBSETS / f"{name}.txt").read_text().split()}


subset = doc_ids(args.subset)
gold = {d for ids in load_questions().expected_doc_ids for d in ids}
bm25 = doc_ids("negatives_bm25") - gold
dense = doc_ids("negatives_dense_text-embedding-3-small") - gold
fill = subset - gold - bm25 - dense
rest_of_corpus = CORPUS_DOCS - len(gold) - len(bm25 | dense)
print(f"fill: {len(fill)} documents, about 1 in {rest_of_corpus / len(fill):.0f} of the rest")

run = json.loads(Path(args.run).read_text())
expected = {q.question_id: set(q.expected_doc_ids) for q in load_split("dev").itertuples()}
for k in (10, 50):
    origins = Counter()
    for qid, ranked in run.items():
        for d in ranked[:k]:
            if d in expected[qid]:
                continue
            if d in gold:
                origins["answer of another question"] += 1
            elif d in bm25 and d in dense:
                origins["decoy of both BM25 and dense"] += 1
            elif d in bm25:
                origins["decoy of BM25 only"] += 1
            elif d in dense:
                origins["decoy of dense only"] += 1
            elif d in fill:
                origins["random fill"] += 1
            else:
                origins["outside the subset (error)"] += 1
    wrong = sum(origins.values())
    print(f"\ntop {k}: {wrong} wrong documents over {len(run)} questions")
    for origin, n in origins.most_common():
        print(f"  {origin:32} {n:6}  {n / wrong:6.1%}  {n / len(run):5.2f} per question")
