"""Call an Azure OpenAI embedding deployment."""

import os
from collections.abc import Iterator, Sequence

import numpy as np
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

PRICE_PER_MILLION = {"text-embedding-3-small": 0.02, "text-embedding-3-large": 0.13}


def client() -> AzureOpenAI:
    return AzureOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        max_retries=10,
    )


def batches(
    sizes: Sequence[int], max_tokens: int = 100_000, max_items: int = 1024
) -> Iterator[tuple[int, int]]:
    """Group consecutive items so that each group stays under a token and an item budget."""
    start, total = 0, 0
    for i, size in enumerate(sizes):
        if i > start and (total + size > max_tokens or i - start == max_items):
            yield start, i
            start, total = i, 0
        total += size
    if start < len(sizes):
        yield start, len(sizes)


def embed(api: AzureOpenAI, deployment: str, texts: list[str]) -> tuple[np.ndarray, int]:
    """Embed texts in one request; return float32 vectors in input order and the tokens billed."""
    response = api.embeddings.create(model=deployment, input=texts)
    data = sorted(response.data, key=lambda d: d.index)
    vectors = np.array([d.embedding for d in data], dtype=np.float32)
    return vectors, response.usage.total_tokens
