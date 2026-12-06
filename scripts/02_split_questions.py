"""Split the 500 questions into dev and test halves, stratified by question type."""

from pathlib import Path

from enterprise_rag.data import load_questions

OUT = Path("evals/splits")
OUT.mkdir(parents=True, exist_ok=True)

qs = load_questions()
dev = qs.groupby("question_type", group_keys=False).sample(frac=0.5, random_state=42)
test = qs.drop(dev.index)

for name, part in [("dev", dev), ("test", test)]:
    ids = sorted(part.question_id)
    (OUT / f"{name}.txt").write_text("\n".join(ids) + "\n")
    print(f"{name}: {len(ids)} questions", part.question_type.value_counts().to_dict())
