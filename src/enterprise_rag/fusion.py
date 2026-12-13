"""Combine several rankings of the same documents into one."""

from collections import defaultdict
from collections.abc import Sequence


def rrf(
    rankings: Sequence[Sequence[str]], k: int = 60, weights: Sequence[float] | None = None
) -> list[str]:
    """Reciprocal rank fusion: each list gives a document weight / (k + rank); best total first.

    Only ranks are used, never raw scores, so lists from methods whose scores are on different
    scales (BM25 and cosine similarity) can be fused without calibration.
    """
    weights = weights or [1.0] * len(rankings)
    if len(weights) != len(rankings):
        raise ValueError("one weight per ranking")
    totals: dict[str, float] = defaultdict(float)
    for ranking, weight in zip(rankings, weights, strict=True):
        for rank, doc in enumerate(ranking, start=1):
            totals[doc] += weight / (k + rank)
    return sorted(totals, key=lambda doc: (-totals[doc], doc))
