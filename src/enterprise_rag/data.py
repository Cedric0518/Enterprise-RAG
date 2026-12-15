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


def load_split(name: str, answerable_only: bool = True) -> pd.DataFrame:
    """Questions of a split ("dev" or "test").

    By default only the questions with at least one expected document, the ones retrieval metrics
    can score; answerable_only=False adds those without one (high level and info not found).
    """
    ids = set((SPLITS / f"{name}.txt").read_text().split())
    qs = load_questions()
    keep = qs.question_id.isin(ids)
    if answerable_only:
        keep &= qs.expected_doc_ids.str.len() > 0
    return qs[keep]
