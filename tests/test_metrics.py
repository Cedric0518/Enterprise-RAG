import pytest

from enterprise_rag.metrics import dedupe, recall_at_k, reciprocal_rank


def test_dedupe_keeps_first_occurrence_in_order():
    assert dedupe(["a", "b", "a", "c", "b"]) == ["a", "b", "c"]


def test_recall_counts_expected_documents_in_top_k():
    ranked = ["a", "b", "c", "d"]
    expected = ["b", "d", "x"]
    assert recall_at_k(ranked, expected, k=2) == pytest.approx(1 / 3)
    assert recall_at_k(ranked, expected, k=4) == pytest.approx(2 / 3)


def test_recall_ignores_duplicates_in_expected_list():
    assert recall_at_k(["a", "b"], ["b", "b"], k=2) == 1.0


def test_recall_ignores_duplicates_in_ranked_list():
    assert recall_at_k(["a", "a", "b"], ["b"], k=2) == 1.0


def test_recall_without_expected_documents_is_an_error():
    with pytest.raises(ValueError):
        recall_at_k(["a"], [], k=1)


def test_reciprocal_rank_uses_first_expected_document():
    assert reciprocal_rank(["a", "b", "c"], ["c", "b"]) == pytest.approx(1 / 2)


def test_reciprocal_rank_is_zero_when_nothing_found_within_k():
    assert reciprocal_rank(["a", "b", "c"], ["c"], k=2) == 0.0
    assert reciprocal_rank(["a", "b"], ["x"]) == 0.0
