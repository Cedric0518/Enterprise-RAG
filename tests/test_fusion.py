import pytest

from enterprise_rag.fusion import rrf


def test_a_document_found_by_both_lists_wins():
    assert rrf([["a", "b", "c"], ["d", "b", "e"]])[0] == "b"


def test_a_single_list_keeps_its_order():
    assert rrf([["a", "b", "c"]]) == ["a", "b", "c"]


def test_every_document_of_every_list_is_kept():
    assert set(rrf([["a", "b"], ["c"]])) == {"a", "b", "c"}


def test_weights_favour_one_list():
    assert rrf([["a", "b"], ["b", "a"]], weights=[3.0, 1.0])[0] == "a"


def test_ties_are_broken_by_id_so_the_result_is_stable():
    assert rrf([["b"], ["a"]]) == ["a", "b"]


def test_one_weight_per_ranking():
    with pytest.raises(ValueError):
        rrf([["a"], ["b"]], weights=[1.0])
