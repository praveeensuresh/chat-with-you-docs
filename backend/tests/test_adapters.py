from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

import httpx
import numpy as np
import pytest
from anthropic import APIConnectionError
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ResponseHandlingException
from qdrant_client.models import Distance, VectorParams

from app.pipeline.adapters import ClaudeLLM, E5Embedder, QdrantStore
from app.pipeline.seams import VECTOR_SIZE, Chunk, ChunkPayload, LLMError, StoreError

_ID_NS = uuid.UUID("c2b7f1a0-5d9e-4b8c-a3f6-1e2d3c4b5a67")


def _make_chunk(
    chunk_id: str,
    vector: list[float],
    document_id: str,
    text: str,
    page: int = 1,
    index: int = 0,
) -> Chunk:
    real_id = str(uuid.uuid5(_ID_NS, chunk_id))
    return Chunk(
        id=real_id,
        vector=vector,
        payload=ChunkPayload(
            text=text,
            document_name=document_id,
            page=page,
            document_id=document_id,
            chunk_index=index,
        ),
    )


def _in_memory_store(collection: str = "test") -> QdrantStore:
    client = QdrantClient(":memory:")
    return QdrantStore(url="", api_key="", collection=collection, _client=client)


def _mock_model_returning(vectors: list[list[float]]) -> MagicMock:
    mock = MagicMock()
    mock.encode.return_value = np.array(vectors)
    return mock


# --- E5Embedder ---


def test_e5_embedder_applies_passage_prefix_to_single_text():
    model = _mock_model_returning([[0.1] * VECTOR_SIZE])
    with patch("app.pipeline.adapters.SentenceTransformer", return_value=model):
        embedder = E5Embedder("test-model")
        embedder.embed_passages(["hello world"])
    model.encode.assert_called_once_with(
        ["passage: hello world"], normalize_embeddings=True
    )


def test_e5_embedder_applies_passage_prefix_to_multiple_texts():
    model = _mock_model_returning([[0.1] * VECTOR_SIZE, [0.2] * VECTOR_SIZE])
    with patch("app.pipeline.adapters.SentenceTransformer", return_value=model):
        embedder = E5Embedder("test-model")
        embedder.embed_passages(["first", "second"])
    model.encode.assert_called_once_with(
        ["passage: first", "passage: second"], normalize_embeddings=True
    )


def test_e5_embedder_applies_query_prefix():
    model = MagicMock()
    model.encode.return_value = np.array([0.1] * VECTOR_SIZE)
    with patch("app.pipeline.adapters.SentenceTransformer", return_value=model):
        embedder = E5Embedder("test-model")
        embedder.embed_query("what is this?")
    model.encode.assert_called_once_with(
        "query: what is this?", normalize_embeddings=True
    )


def test_e5_embedder_returns_768_floats_per_passage():
    model = _mock_model_returning([[0.5] * VECTOR_SIZE])
    with patch("app.pipeline.adapters.SentenceTransformer", return_value=model):
        embedder = E5Embedder("test-model")
        result = embedder.embed_passages(["some text"])
    assert len(result) == 1
    assert len(result[0]) == VECTOR_SIZE
    assert all(isinstance(v, float) for v in result[0])


def test_e5_embedder_returns_one_vector_per_passage_for_multiple_texts():
    model = _mock_model_returning(
        [[0.1] * VECTOR_SIZE, [0.2] * VECTOR_SIZE, [0.3] * VECTOR_SIZE]
    )
    with patch("app.pipeline.adapters.SentenceTransformer", return_value=model):
        embedder = E5Embedder("test-model")
        result = embedder.embed_passages(["a", "b", "c"])
    assert len(result) == 3


def test_e5_embedder_returns_768_floats_for_query():
    model = MagicMock()
    model.encode.return_value = np.array([0.5] * VECTOR_SIZE)
    with patch("app.pipeline.adapters.SentenceTransformer", return_value=model):
        embedder = E5Embedder("test-model")
        result = embedder.embed_query("a question")
    assert len(result) == VECTOR_SIZE
    assert all(isinstance(v, float) for v in result)


def test_e5_embedder_loads_the_model_it_is_given_only_when_it_embeds():
    with patch("app.pipeline.adapters.SentenceTransformer") as loader:
        embedder = E5Embedder("intfloat/e5-base")
        assert loader.call_count == 0
        embedder.embed_query("a question")
    loader.assert_called_once_with("intfloat/e5-base")


def test_e5_embedder_loads_the_model_once_across_calls():
    with patch("app.pipeline.adapters.SentenceTransformer") as loader:
        embedder = E5Embedder("intfloat/e5-base")
        embedder.embed_query("first")
        embedder.embed_passages(["second"])
    assert loader.call_count == 1


# --- QdrantStore ---


def test_qdrant_store_creates_collection_on_init():
    client = QdrantClient(":memory:")
    QdrantStore(url="", api_key="", collection="mydocs", _client=client)
    names = [c.name for c in client.get_collections().collections]
    assert "mydocs" in names


def test_qdrant_store_collection_uses_vector_size_768_and_cosine():
    client = QdrantClient(":memory:")
    QdrantStore(url="", api_key="", collection="mydocs", _client=client)
    info = client.get_collection("mydocs")
    params = info.config.params.vectors
    assert isinstance(params, VectorParams)
    assert params.size == VECTOR_SIZE
    assert params.distance == Distance.COSINE


def test_qdrant_store_does_not_error_if_collection_already_exists():
    client = QdrantClient(":memory:")
    QdrantStore(url="", api_key="", collection="mydocs", _client=client)
    QdrantStore(url="", api_key="", collection="mydocs", _client=client)


def test_qdrant_store_upsert_and_search_round_trip():
    store = _in_memory_store()
    vector = [0.1] * VECTOR_SIZE
    chunk = _make_chunk("id-1", vector, "report.pdf", "some text about Paris", page=3)
    store.upsert([chunk])
    results = store.search(vector, top_k=1)
    assert len(results) == 1
    r = results[0]
    assert r.payload.text == "some text about Paris"
    assert r.payload.document_name == "report.pdf"
    assert r.payload.page == 3
    assert isinstance(r.score, float)


def test_qdrant_store_search_respects_top_k():
    store = _in_memory_store()
    for i in range(5):
        v = [float(i + 1) / 10] * VECTOR_SIZE
        store.upsert([_make_chunk(f"id-{i}", v, "doc.pdf", f"text {i}", index=i)])
    results = store.search([0.3] * VECTOR_SIZE, top_k=2)
    assert len(results) == 2


def test_qdrant_store_top_k_larger_than_stored_returns_all():
    store = _in_memory_store()
    store.upsert([_make_chunk("id-1", [0.1] * VECTOR_SIZE, "doc.pdf", "text", index=0)])
    results = store.search([0.1] * VECTOR_SIZE, top_k=50)
    assert len(results) == 1


def test_qdrant_store_delete_by_document_removes_only_that_document():
    store = _in_memory_store()
    store.upsert(
        [
            _make_chunk("id-a", [0.1] * VECTOR_SIZE, "a.pdf", "text A", index=0),
            _make_chunk("id-b", [0.2] * VECTOR_SIZE, "b.pdf", "text B", index=0),
        ]
    )
    store.delete_by_document("a.pdf")
    results = store.search([0.1] * VECTOR_SIZE, top_k=10)
    doc_ids = {r.payload.document_id for r in results}
    assert doc_ids == {"b.pdf"}


def test_qdrant_store_delete_by_document_does_not_error_when_none_match():
    store = _in_memory_store()
    store.delete_by_document("nonexistent.pdf")


def test_qdrant_store_clear_empties_the_store():
    store = _in_memory_store()
    store.upsert([_make_chunk("id-1", [0.1] * VECTOR_SIZE, "doc.pdf", "text", index=0)])
    store.clear()
    results = store.search([0.1] * VECTOR_SIZE, top_k=10)
    assert results == []


def test_qdrant_store_search_returns_all_payload_fields():
    store = _in_memory_store()
    chunk = _make_chunk(
        "id-x", [0.5] * VECTOR_SIZE, "spec.pdf", "detailed text here", page=7, index=3
    )
    store.upsert([chunk])
    results = store.search([0.5] * VECTOR_SIZE, top_k=1)
    p = results[0].payload
    assert p.document_id == "spec.pdf"
    assert p.chunk_index == 3
    assert p.document_name == "spec.pdf"
    assert p.page == 7
    assert p.text == "detailed text here"


def test_qdrant_store_search_returns_results_in_score_descending_order():
    store = _in_memory_store()
    near = _make_chunk("near", [1.0] + [0.0] * (VECTOR_SIZE - 1), "doc.pdf", "near text", index=0)
    far = _make_chunk("far", [0.0] + [1.0] + [0.0] * (VECTOR_SIZE - 2), "doc.pdf", "far text", index=1)
    store.upsert([far, near])
    query = [1.0] + [0.0] * (VECTOR_SIZE - 1)
    results = store.search(query, top_k=2)
    assert len(results) == 2
    assert results[0].score >= results[1].score
    assert results[0].payload.text == "near text"


# --- ClaudeLLM ---


def _claude_reply(*blocks: tuple[str, str], input_tokens: int, output_tokens: int) -> MagicMock:
    response = MagicMock()
    response.content = [MagicMock(type=kind, text=text) for kind, text in blocks]
    response.usage.input_tokens = input_tokens
    response.usage.output_tokens = output_tokens
    return response


def test_claude_llm_sends_model_max_tokens_system_and_prompt():
    client = MagicMock()
    client.messages.create.return_value = _claude_reply(
        ("text", "hi"), input_tokens=1, output_tokens=1
    )
    with patch("app.pipeline.adapters.Anthropic", return_value=client) as anthropic_class:
        llm = ClaudeLLM(api_key="secret", model="claude-test", max_tokens=321)
        llm.complete("system rule", "user question")
    anthropic_class.assert_called_once_with(api_key="secret")
    client.messages.create.assert_called_once_with(
        model="claude-test",
        max_tokens=321,
        system="system rule",
        messages=[{"role": "user", "content": "user question"}],
    )


def test_claude_llm_reads_text_blocks_and_both_token_counts():
    client = MagicMock()
    client.messages.create.return_value = _claude_reply(
        ("thinking", ""),
        ("text", "Paris "),
        ("text", "[1]."),
        input_tokens=120,
        output_tokens=34,
    )
    with patch("app.pipeline.adapters.Anthropic", return_value=client):
        reply = ClaudeLLM(api_key="k", model="m", max_tokens=10).complete("s", "p")
    assert reply.text == "Paris [1]."
    assert reply.input_tokens == 120
    assert reply.output_tokens == 34


def test_claude_llm_turns_an_anthropic_error_into_llm_error_chained_to_it():
    original = APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))
    client = MagicMock()
    client.messages.create.side_effect = original
    with patch("app.pipeline.adapters.Anthropic", return_value=client):
        llm = ClaudeLLM(api_key="k", model="m", max_tokens=10)
        with pytest.raises(LLMError) as raised:
            llm.complete("s", "p")
    assert raised.value.__cause__ is original


@pytest.mark.parametrize(
    ("client_method", "call"),
    [
        ("upsert", lambda store: store.upsert([_make_chunk("a", [0.0] * VECTOR_SIZE, "doc", "text")])),
        ("delete", lambda store: store.delete_by_document("doc")),
        ("query_points", lambda store: store.search([0.0] * VECTOR_SIZE, top_k=5)),
        ("delete_collection", lambda store: store.clear()),
    ],
)
def test_qdrant_store_raises_store_error_chained_to_a_client_failure(client_method, call):
    client = MagicMock()
    client.get_collections.return_value.collections = []
    store = QdrantStore(url="", api_key="", collection="c", _client=client)
    original = ResponseHandlingException(ConnectionError("down"))
    getattr(client, client_method).side_effect = original

    with pytest.raises(StoreError) as raised:
        call(store)

    assert raised.value.__cause__ is original
