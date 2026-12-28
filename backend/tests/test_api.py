from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_embedder, get_llm, get_store
from app.pipeline.fakes import FakeEmbedder, FakeLLM, FakeVectorStore
from app.pipeline.seams import Chunk, ChunkPayload

client = TestClient(app)


def _seeded_store(*chunks: tuple[str, str, int]) -> FakeVectorStore:
    store = FakeVectorStore()
    for index, (text, document_name, page) in enumerate(chunks):
        store.upsert(
            [
                Chunk(
                    id=f"{document_name}:{index}",
                    vector=FakeEmbedder().embed_passages([text])[0],
                    payload=ChunkPayload(
                        text=text,
                        document_name=document_name,
                        page=page,
                        document_id=document_name,
                        chunk_index=index,
                    ),
                )
            ]
        )
    return store


@pytest.fixture
def adapters():
    def use(store: FakeVectorStore, llm: FakeLLM) -> None:
        app.dependency_overrides[get_embedder] = FakeEmbedder
        app.dependency_overrides[get_store] = lambda: store
        app.dependency_overrides[get_llm] = lambda: llm

    yield use
    app.dependency_overrides.clear()


def test_answers_returns_the_answer_with_citations_and_token_counts(adapters):
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    adapters(store, FakeLLM(["Paris is the capital [1]."]))

    reply = client.post(
        "/answers", json={"question": "What is the capital of France?", "history": []}
    )

    assert reply.status_code == 200
    assert reply.json() == {
        "text": "Paris is the capital [1].",
        "found": True,
        "citations": [
            {
                "document_name": "geo.pdf",
                "page": 3,
                "text": "Paris is the capital of France.",
            }
        ],
        "input_tokens": 10,
        "output_tokens": 5,
    }


def test_answers_returns_a_refusal_as_200_when_no_chunk_matches(adapters):
    adapters(FakeVectorStore(), FakeLLM([]))

    reply = client.post(
        "/answers", json={"question": "Who won in 1998?", "history": []}
    )

    assert reply.status_code == 200
    assert reply.json()["found"] is False
    assert reply.json()["text"] == "I could not find the answer in your Documents."
    assert reply.json()["citations"] == []


def test_answers_uses_the_server_top_k_and_ignores_top_k_in_the_body(adapters):
    store = _seeded_store(*((f"Fact number {n}.", "facts.pdf", n) for n in range(8)))
    adapters(store, FakeLLM(["Fact [1]."]))

    reply = client.post(
        "/answers", json={"question": "Tell me a fact.", "history": [], "top_k": 1}
    )

    assert reply.status_code == 200
    assert ("search", 5) in store.calls
    assert ("search", 1) not in store.calls


def test_answers_reply_carries_cors_header_for_the_page_origin(adapters):
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    adapters(store, FakeLLM(["Paris [1]."]))

    reply = client.post(
        "/answers",
        json={"question": "Capital of France?", "history": []},
        headers={"Origin": "http://localhost:3000"},
    )

    assert reply.status_code == 200
    assert reply.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_answers_rewrites_a_follow_up_with_the_turns_in_history(adapters):
    store = _seeded_store(("Lyon is the third largest city.", "geo.pdf", 4))
    llm = FakeLLM(["Which city is the third largest?", "Lyon [1]."])
    adapters(store, llm)

    reply = client.post(
        "/answers",
        json={
            "question": "And the third one?",
            "history": [
                {"question": "Name the largest city.", "answer": "Paris [1]."}
            ],
        },
    )

    assert reply.status_code == 200
    rewrite_prompt = llm.calls[0][1]
    assert "Name the largest city." in rewrite_prompt
    assert "Paris [1]." in rewrite_prompt
    assert "And the third one?" in rewrite_prompt
