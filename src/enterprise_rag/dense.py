"""Exact dense search: cosine similarity between queries and every vector."""

from collections.abc import Iterable

import numpy as np


def normalize(x: np.ndarray) -> np.ndarray:
    """Scale each row to length 1, so that a dot product is a cosine similarity."""
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def search(parts: Iterable[np.ndarray], queries: np.ndarray, k: int) -> np.ndarray:
    """Row ids of the k vectors closest to each query, best first.

    The vectors come in consecutive parts (one shard file each) so that the whole collection
    never has to fit in memory; only the best k candidates per query are kept between parts.
    """
    q = normalize(queries.astype(np.float32))
    top_scores = np.empty((len(q), 0), dtype=np.float32)
    top_ids = np.empty((len(q), 0), dtype=np.int64)
    offset = 0
    for part in parts:
        scores = q @ normalize(np.asarray(part, dtype=np.float32)).T
        ids = np.broadcast_to(np.arange(offset, offset + len(part)), scores.shape)
        offset += len(part)
        scores = np.hstack([top_scores, scores])
        ids = np.hstack([top_ids, ids])
        if scores.shape[1] > k:
            keep = np.argpartition(-scores, k, axis=1)[:, :k]
            scores = np.take_along_axis(scores, keep, axis=1)
            ids = np.take_along_axis(ids, keep, axis=1)
        top_scores, top_ids = scores, ids
    order = np.argsort(-top_scores, axis=1)
    return np.take_along_axis(top_ids, order, axis=1)
