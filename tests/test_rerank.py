from enterprise_rag.rerank import ScoreCache, order, truncate


def test_order_puts_the_best_score_first():
    assert order(["a", "b", "c"], {"a": 0.1, "b": 0.9, "c": 0.5}) == ["b", "c", "a"]


def test_order_keeps_the_first_stage_order_on_ties():
    assert order(["a", "b", "c"], {"a": 0.5, "b": 0.5, "c": 0.9}) == ["c", "a", "b"]


def test_truncate_leaves_short_text_alone():
    assert truncate("a short text", 100) == ("a short text", False)


def test_truncate_cuts_long_text_to_the_budget():
    text, cut = truncate("word " * 500, 50)
    assert cut
    assert len(text.split()) <= 50


def test_cache_survives_a_restart(tmp_path):
    path = tmp_path / "scores.jsonl"
    ScoreCache(path).add("q1", {"a": 0.7, "b": 0.2})
    cache = ScoreCache(path)
    assert cache.missing("q1", ["a", "b", "c"]) == ["c"]
    assert cache.get("q1", ["a", "b"]) == {"a": 0.7, "b": 0.2}


def test_cache_ignores_a_line_cut_by_a_crash(tmp_path):
    path = tmp_path / "scores.jsonl"
    ScoreCache(path).add("q1", {"a": 0.7})
    with path.open("a") as f:
        f.write('{"qid": "q1", "doc_')
    assert ScoreCache(path).missing("q1", ["a", "b"]) == ["b"]
