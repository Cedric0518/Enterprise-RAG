"""Build two retrieval subsets of the corpus: one with hard negatives, one random."""

import random
from pathlib import Path

import tantivy

from enterprise_rag.data import connect, load_questions

SIZE = 50_000
NEGATIVES_PER_QUESTION = 50
SEED = 42
OUT = Path("evals/subsets")

con = connect()
all_uids = [uid for (uid,) in con.execute("SELECT uid FROM docs ORDER BY uid").fetchall()]
questions = load_questions()

# 1. Every version of every expected document, for all 500 questions.
expected_doc_ids = {d for ids in questions.expected_doc_ids for d in ids}
gold = {
    uid
    for (uid,) in con.execute(
        "SELECT uid FROM docs WHERE doc_id IN (SELECT unnest(?))", [list(expected_doc_ids)]
    ).fetchall()
}

# 2. Hard negatives: what BM25 finds for each question on the full corpus.
index = tantivy.Index.open("data/indexes/bm25")
searcher = index.searcher()
hard = set()
for question in questions.question:
    query, _errors = index.parse_query_lenient(question, ["title", "content"])
    for _score, address in searcher.search(query, NEGATIVES_PER_QUESTION).hits:
        hard.add(searcher.doc(address)["uid"][0])
hard -= gold

# 3. Fill both subsets with random documents up to SIZE.
rng = random.Random(SEED)
rest = [uid for uid in all_uids if uid not in gold and uid not in hard]
hard_subset = gold | hard | set(rng.sample(rest, SIZE - len(gold) - len(hard)))
rest = [uid for uid in all_uids if uid not in gold]
random_subset = gold | set(rng.sample(rest, SIZE - len(gold)))

OUT.mkdir(parents=True, exist_ok=True)
for name, subset in [("hard_50k", hard_subset), ("random_50k", random_subset)]:
    (OUT / f"{name}.txt").write_text("\n".join(sorted(subset)) + "\n")
print(f"gold {len(gold)}, hard negatives {len(hard)}, subsets of {SIZE} written to {OUT}")
