"""Answer a question from retrieved documents, with the benchmark's own answer prompt."""

from collections.abc import Mapping, Sequence

from enterprise_rag.chunking import normalize

# The answer prompt of EnterpriseRAG-Bench (src/prompts/vector_search_answer_gen.py, MIT License,
# Copyright (c) 2026 DanswerAI, Inc.), word for word, so that answers are produced the way the
# benchmark's own baselines produce them. Split into pieces only to fit the line length.
ANSWER_GEN_PROMPT = (
    "\nYou are a helpful and precise assistant that generates answers based on the provided "
    "documents. The documents came from a retrieval system which is imperfect. Base your answer "
    "purely on the documents and do not make up any information. Many of the documents provided "
    "are likely to be irrelevant. Be concise and only provide information directly relevant to "
    "the query.\n\n## Context Documents\n{context_documents}\n\n## Question\n{question}\n\n"
    "## Answer\nOutput your answer below, do not include any additional text or formatting:\n"
)
REFUSAL = "The information needed to answer this question is not in the available documents."


def format_context(doc_ids: Sequence[str], documents: Mapping[str, tuple[str, str]]) -> str:
    """Numbered documents with their ID and title, in the benchmark's own layout."""
    parts = []
    for i, doc in enumerate(doc_ids, start=1):
        title, content = documents[doc]
        parts.append(f"--- Document {i} (ID: {doc}) ---\nTitle: {title}\n\n{normalize(content)}")
    return "\n\n".join(parts)


def build_prompt(
    question: str, doc_ids: Sequence[str], documents: Mapping[str, tuple[str, str]]
) -> str:
    context = format_context(doc_ids, documents)
    return ANSWER_GEN_PROMPT.format(context_documents=context, question=question)


def answer_text(response) -> str:
    """The text of a Claude response, without its thinking blocks."""
    return "".join(block.text for block in response.content if block.type == "text").strip()
