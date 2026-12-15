from types import SimpleNamespace

from enterprise_rag.generation import answer_text, build_prompt, format_context

DOCS = {"d1": ("First title", "first content"), "d2": ("Second title", "second content")}


def test_documents_are_numbered_in_rank_order_with_their_id():
    context = format_context(["d2", "d1"], DOCS)
    assert context.index("Document 1 (ID: d2)") < context.index("Document 2 (ID: d1)")
    assert "Title: Second title\n\nsecond content" in context


def test_the_prompt_holds_the_question_and_the_documents():
    prompt = build_prompt("What is in d1?", ["d1"], DOCS)
    assert "## Question\nWhat is in d1?" in prompt
    assert "first content" in prompt


def test_only_text_blocks_make_the_answer():
    response = SimpleNamespace(
        content=[
            SimpleNamespace(type="thinking", thinking="let me check"),
            SimpleNamespace(type="text", text=" The answer. "),
        ]
    )
    assert answer_text(response) == "The answer."
