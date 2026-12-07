from enterprise_rag.chunking import n_tokens, normalize, split_text

PARAGRAPHS = [f"Paragraph {i}. " + "word " * 40 for i in range(20)]


def test_short_text_is_one_chunk():
    assert split_text("hello world", 10) == ["hello world"]


def test_blank_text_gives_no_chunk():
    assert split_text("  \n\n ", 10) == []


def test_chunks_respect_the_budget():
    chunks = split_text("\n\n".join(PARAGRAPHS), 100)
    assert len(chunks) > 1
    assert all(n_tokens(c) <= 100 for c in chunks)


def test_paragraphs_that_fit_are_kept_whole():
    chunks = split_text("\n\n".join(PARAGRAPHS), 100)
    assert all(any(p in c for c in chunks) for p in PARAGRAPHS)


def test_text_without_separators_is_cut_by_tokens():
    text = "a" * 5000
    chunks = split_text(text, 100)
    assert all(n_tokens(c) <= 100 for c in chunks)
    assert "".join(chunks) == text


def test_escaped_newlines_become_real_ones():
    assert normalize("a\\nb\\nc") == "a\nb\nc"


def test_code_with_a_few_escapes_is_left_alone():
    text = 'print("x\\n")\nprint("y")\nprint("z")'
    assert normalize(text) == text
