"""Retrieval metrics, computed on document ids."""

from collections.abc import Sequence


def dedupe(ranked: Sequence[str]) -> list[str]:
    """Keep the first occurrence of each id, in rank order."""
    seen: set[str] = set()
    out: list[str] = []
    for doc_id in ranked:
        if doc_id not in seen:
            seen.add(doc_id)
            out.append(doc_id)
    return out


def recall_at_k(ranked: Sequence[str], expected: Sequence[str], k: int) -> float:
    """Share of the expected documents found in the first k results."""
    gold = set(expected)
    if not gold:
        raise ValueError("recall is undefined without expected documents")
    top = set(dedupe(ranked)[:k])
    return len(top & gold) / len(gold)


def reciprocal_rank(ranked: Sequence[str], expected: Sequence[str], k: int = 10) -> float:
    """1 / rank of the first expected document within the first k results, 0 if none."""
    gold = set(expected)
    for rank, doc_id in enumerate(dedupe(ranked)[:k], start=1):
        if doc_id in gold:
            return 1 / rank
    return 0.0
