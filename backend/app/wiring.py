from app.config import settings
from app.pipeline.adapters import ClaudeLLM, E5Embedder, QdrantStore


def make_embedder() -> E5Embedder:
    return E5Embedder(settings.embedding_model)


def make_store() -> QdrantStore:
    return QdrantStore(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
        collection=settings.qdrant_collection,
    )


def make_llm() -> ClaudeLLM:
    return ClaudeLLM(
        api_key=settings.anthropic_api_key,
        model=settings.answer_model,
        max_tokens=settings.answer_max_tokens,
    )
