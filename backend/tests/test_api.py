from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_embedder, get_llm, get_store
from app.pipeline.fakes import FakeEmbedder, FakeLLM, FakeVectorStore
from app.pipeline.seams import Chunk, ChunkPayload, LLMError, StoreError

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


def _assert_problem(reply, status: int, title: str) -> dict:
    assert reply.status_code == status
    assert reply.headers["content-type"] == "application/problem+json"
    body = reply.json()
    assert body["type"] == "about:blank"
    assert body["title"] == title
    assert body["status"] == status
    assert body["detail"]
    return body


class _FailingStore(FakeVectorStore):
    def search(self, query_vector, top_k):
        raise StoreError("qdrant internals: connection refused")


class _BrokenEmbedder(FakeEmbedder):
    def embed_query(self, text):
        raise RuntimeError("secret internals")


_TURN = {"question": "Q?", "answer": "A."}


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"question": "   ", "history": []}, "question"),
        ({"question": "x" * 2001, "history": []}, "question"),
        ({"question": "Why?", "history": [_TURN] * 7}, "6 Turns"),
        ({"question": "Why?", "history": [{"question": "q" * 4001, "answer": "a"}]}, "4,000"),
        ({"question": "Why?", "history": [{"question": "q", "answer": "a" * 4001}]}, "4,000"),
    ],
)
def test_answers_rejects_a_request_over_the_limits_with_422_problem(adapters, body, field):
    adapters(FakeVectorStore(), FakeLLM([]))

    reply = client.post("/answers", json=body)

    problem = _assert_problem(reply, 422, "Unprocessable Content")
    assert field in problem["detail"]


@pytest.mark.parametrize(
    ("body", "detail"),
    [
        ({"question": "Why?", "history": "x"}, '"history" list'),
        ({"question": "Why?", "history": [{"question": "q"}]}, '"answer"'),
        ({"history": []}, '"question"'),
    ],
)
def test_answers_422_detail_names_the_real_error(adapters, body, detail):
    adapters(FakeVectorStore(), FakeLLM([]))

    reply = client.post("/answers", json=body)

    problem = _assert_problem(reply, 422, "Unprocessable Content")
    assert detail in problem["detail"]
    assert "6 Turns" not in problem["detail"]
    assert "4,000" not in problem["detail"]


def test_answers_accepts_a_question_of_2000_characters_after_trimming(adapters):
    adapters(FakeVectorStore(), FakeLLM(["rewritten question"]))

    reply = client.post("/answers", json={"question": "  " + "x" * 2000 + "  ", "history": [_TURN] * 6})

    assert reply.status_code == 200


def test_answers_returns_502_problem_without_the_text_of_an_llm_error(adapters):
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    adapters(store, FakeLLM([LLMError("rate limited by upstream")]))

    reply = client.post("/answers", json={"question": "Capital of France?", "history": []})

    _assert_problem(reply, 502, "Bad Gateway")
    assert "rate limited" not in reply.text


def test_answers_returns_503_problem_when_the_store_fails(adapters):
    adapters(_FailingStore(), FakeLLM(["unused"]))

    reply = client.post("/answers", json={"question": "Capital of France?", "history": []})

    _assert_problem(reply, 503, "Service Unavailable")
    assert "qdrant internals" not in reply.text


def test_answers_returns_503_problem_when_the_api_key_is_missing(adapters):
    adapters(FakeVectorStore(), None)

    reply = client.post("/answers", json={"question": "Capital of France?", "history": []})

    problem = _assert_problem(reply, 503, "Service Unavailable")
    assert "API key" in problem["detail"]
    assert client.get("/health").status_code == 200


def test_answers_returns_500_problem_without_exception_text_for_any_other_failure(adapters):
    adapters(FakeVectorStore(), FakeLLM([]))
    app.dependency_overrides[get_embedder] = _BrokenEmbedder

    reply = client.post("/answers", json={"question": "Capital of France?", "history": []})

    _assert_problem(reply, 500, "Internal Server Error")
    assert "secret internals" not in reply.text


def test_an_unknown_path_returns_404_problem():
    _assert_problem(client.get("/nowhere"), 404, "Not Found")


def test_a_wrong_method_returns_405_problem_with_allow_header():
    reply = client.get("/answers")

    _assert_problem(reply, 405, "Method Not Allowed")
    assert reply.headers["allow"] == "POST"


def test_422_and_502_problems_carry_cors_header_for_the_page_origin(adapters):
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    adapters(store, FakeLLM([LLMError("down")]))
    origin = {"Origin": "http://localhost:3000"}

    invalid = client.post("/answers", json={"question": ""}, headers=origin)
    failed = client.post("/answers", json={"question": "Capital?", "history": []}, headers=origin)

    assert invalid.status_code == 422
    assert failed.status_code == 502
    for reply in (invalid, failed):
        assert reply.headers["access-control-allow-origin"] == "http://localhost:3000"
