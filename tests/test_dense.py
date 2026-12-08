import numpy as np

from enterprise_rag.dense import search


def test_search_matches_brute_force_across_parts():
    rng = np.random.default_rng(0)
    vectors = rng.normal(size=(1000, 16)).astype(np.float32)
    queries = rng.normal(size=(5, 16)).astype(np.float32)
    parts = [vectors[:300], vectors[300:301], vectors[301:]]
    v = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    q = queries / np.linalg.norm(queries, axis=1, keepdims=True)
    expected = np.argsort(-(q @ v.T), axis=1)[:, :10]
    assert (search(parts, queries, k=10) == expected).all()


def test_k_larger_than_the_collection_returns_everything_ranked():
    vectors = np.eye(3, dtype=np.float32)
    query = np.array([[0.0, 1.0, 0.1]], dtype=np.float32)
    assert search([vectors], query, k=10).tolist() == [[1, 2, 0]]
