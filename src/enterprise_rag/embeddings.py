"""Call an embedding model: Azure OpenAI or Cohere, chosen with EMBED_PROVIDER."""

import os
from collections.abc import Iterator, Sequence

import cohere
import numpy as np
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

PROVIDER = os.environ.get("EMBED_PROVIDER", "azure")
PRICE_PER_MILLION = {
    "text-embedding-3-small": 0.02,
    "text-embedding-3-large": 0.13,
    "embed-v5.0-pro": 0.12,
    "embed-v5.0-fast": 0.08,
}
MAX_ITEMS = 96 if PROVIDER == "cohere" else 1024
COHERE_DIMENSION = 1536


def model_name() -> str:
    """The deployment (Azure) or model (Cohere) used for every call of this run."""
    if PROVIDER == "cohere":
        return os.environ.get("COHERE_EMBED_MODEL", "embed-v5.0-pro")
    return os.environ["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"]


def client() -> AzureOpenAI | cohere.ClientV2:
    if PROVIDER == "cohere":
        return cohere.ClientV2(api_key=os.environ["COHERE_API_KEY"], max_retries=10)
    return AzureOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        max_retries=10,
    )


def batches(
    sizes: Sequence[int], max_tokens: int = 100_000, max_items: int = MAX_ITEMS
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


def embed(api, model: str, texts: list[str], role: str = "document") -> tuple[np.ndarray, int]:
    """Embed texts in one request; return float32 vectors in input order and the tokens billed.

    role is "document" for what goes into the index and "query" for questions. Cohere builds
    different vectors for each role; OpenAI models ignore it.
    """
    if PROVIDER == "cohere":
        response = api.embed(
            model=model,
            texts=texts,
            input_type=f"search_{role}",
            embedding_types=["float"],
            output_dimension=COHERE_DIMENSION,
        )
        vectors = np.array(response.embeddings.float, dtype=np.float32)
        return vectors, response.meta.billed_units.input_tokens or 0
    response = api.embeddings.create(model=model, input=texts)
    data = sorted(response.data, key=lambda d: d.index)
    vectors = np.array([d.embedding for d in data], dtype=np.float32)
    return vectors, response.usage.total_tokens


def embed_many(api, model: str, texts: list[str], role: str = "document") -> tuple[np.ndarray, int]:
    """Embed a list of any length, in requests of at most MAX_ITEMS texts."""
    parts, tokens = [], 0
    for a, b in batches([1] * len(texts)):
        vectors, billed = embed(api, model, texts[a:b], role)
        parts.append(vectors)
        tokens += billed
    return np.vstack(parts), tokens
