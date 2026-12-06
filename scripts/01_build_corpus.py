"""Build data/processed/corpus.parquet from the raw download."""

from pathlib import Path

import duckdb

RAW = Path("data/raw/documents.parquet")
OUT = Path("data/processed/corpus.parquet")
OUT.parent.mkdir(parents=True, exist_ok=True)

con = duckdb.connect()
con.sql(f"""
COPY (
    SELECT
        doc_id || '#' || row_number() OVER (
            PARTITION BY doc_id ORDER BY source_type, title, md5(content)
        ) AS uid,
        doc_id,
        source_type AS source,
        title,
        content,
        length(content) AS n_chars
    FROM read_parquet('{RAW.as_posix()}')
) TO '{OUT.as_posix()}' (FORMAT parquet, COMPRESSION zstd)
""")

[(n, n_uid, n_doc)] = con.execute(f"""
    SELECT count(*), count(DISTINCT uid), count(DISTINCT doc_id)
    FROM read_parquet('{OUT.as_posix()}')
""").fetchall()
print(f"{n} rows, {n_uid} unique uid, {n_doc} unique doc_id")
assert n == n_uid, "every row must have a unique uid"
