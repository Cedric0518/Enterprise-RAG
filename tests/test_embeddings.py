from enterprise_rag.embeddings import batches


def test_batches_cover_every_item_in_order():
    groups = list(batches([10] * 25, max_tokens=100, max_items=1000))
    assert groups == [(0, 10), (10, 20), (20, 25)]


def test_batches_respect_the_item_limit():
    groups = list(batches([1] * 10, max_tokens=1000, max_items=4))
    assert groups == [(0, 4), (4, 8), (8, 10)]


def test_an_item_over_the_budget_gets_its_own_batch():
    groups = list(batches([5, 500, 5], max_tokens=100, max_items=10))
    assert groups == [(0, 1), (1, 2), (2, 3)]


def test_no_items_gives_no_batch():
    assert list(batches([])) == []
