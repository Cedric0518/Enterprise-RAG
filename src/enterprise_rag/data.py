"""Data access for the project: one place for paths and loading."""

from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "processed" / "corpus.parquet"
QUESTIONS = ROOT / "data" / "raw" / "questions.jsonl"


def connect() -> duckdb.DuckDBPyConnection:
    """DuckDB connection with a `docs` view on the corpus (nothing is loaded in memory)."""
    con = duckdb.connect()
    con.sql(f"CREATE VIEW docs AS SELECT * FROM read_parquet('{CORPUS.as_posix()}')")
    return con


def load_questions() -> pd.DataFrame:
    """The 500 questions, with their list of expected documents."""
    return pd.read_json(QUESTIONS, lines=True)




SPLITS = ROOT / "evals" / "splits"


def load_split(name: str) -> pd.DataFrame:
    """Questions of a split ("dev" or "test") that have at least one expected document."""
    ids = set((SPLITS / f"{name}.txt").read_text().split())
    qs = load_questions()
    return qs[qs.question_id.isin(ids) & (qs.expected_doc_ids.str.len() > 0)]