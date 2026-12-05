"""Download the corpus and the questions from Hugging Face (run once)."""

from pathlib import Path

from datasets import load_dataset

REPO = "onyx-dot-app/EnterpriseRAG-Bench"
RAW = Path("data/raw")
RAW.mkdir(parents=True, exist_ok=True)

docs = load_dataset(REPO, "documents", split="test")
print(docs)
docs.to_parquet(RAW / "documents.parquet")

questions = load_dataset(REPO, "questions", split="test")
print(questions)
questions.to_json(RAW / "questions.jsonl", lines=True, force_ascii=False)
