from __future__ import annotations

import pytest

from app.pipeline.answer import Turn, answer
from app.pipeline.fakes import FakeEmbedder, FakeLLM, FakeVectorStore
from app.pipeline.seams import Chunk, ChunkPayload, LLMError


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


def _chunk_number(prompt: str, text: str) -> int:
    line = next(line for line in prompt.splitlines() if text in line)
    return int(line.split("[", 1)[1].split("]", 1)[0])


def test_answer_cites_only_marked_hits_renumbered_in_marker_order():
    store = _seeded_store(
        ("Paris is the capital of France.", "geo.pdf", 3),
        ("Berlin is the capital of Germany.", "geo.pdf", 4),
        ("Rome is the capital of Italy.", "geo.pdf", 5),
    )
    llm = FakeLLM(["placeholder"])
    answer("capitals?", [], FakeEmbedder(), store, llm)
    _, prompt = llm.calls[0]
    berlin = _chunk_number(prompt, "Berlin")
    paris = _chunk_number(prompt, "Paris")

    llm = FakeLLM([f"Berlin is German [{berlin}]. Paris is French [{paris}]."])
    result = answer("capitals?", [], FakeEmbedder(), store, llm)

    assert result.found is True
    assert result.text == "Berlin is German [1]. Paris is French [2]."
    assert [hit.text for hit in result.citations] == [
        "Berlin is the capital of Germany.",
        "Paris is the capital of France.",
    ]
    assert result.citations[0].document_name == "geo.pdf"
    assert result.citations[0].page == 4


def test_answer_prompt_numbers_each_chunk_with_document_name_and_page():
    store = _seeded_store(
        ("Paris is the capital of France.", "geo.pdf", 3),
        ("The Seine flows through Paris.", "rivers.pdf", 9),
    )
    llm = FakeLLM(["Paris [1]."])
    answer("where is Paris?", [], FakeEmbedder(), store, llm)
    system, prompt = llm.calls[0]

    assert "where is Paris?" in prompt
    lines = {_chunk_number(prompt, "capital"), _chunk_number(prompt, "Seine")}
    assert lines == {1, 2}
    paris_line = next(line for line in prompt.splitlines() if "capital" in line)
    assert "geo.pdf" in paris_line and "3" in paris_line
    seine_line = next(line for line in prompt.splitlines() if "Seine" in line)
    assert "rivers.pdf" in seine_line and "9" in seine_line
    assert "NOT_IN_DOCUMENTS" in system
    assert "Seine" not in system


def test_answer_searches_with_default_top_k_of_five():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    answer("q", [], FakeEmbedder(), store, FakeLLM(["a"]))
    assert ("search", 5) in store.calls


def test_answer_honours_top_k_when_passed():
    store = _seeded_store(
        ("Paris is the capital of France.", "geo.pdf", 3),
        ("Berlin is the capital of Germany.", "geo.pdf", 4),
        ("Rome is the capital of Italy.", "geo.pdf", 5),
    )
    llm = FakeLLM(["a"])
    answer("q", [], FakeEmbedder(), store, llm, top_k=2)
    assert ("search", 2) in store.calls
    _, prompt = llm.calls[0]
    assert prompt.count("geo.pdf") == 2


def test_answer_carries_token_counts_from_the_reply():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    result = answer("q", [], FakeEmbedder(), store, FakeLLM(["Paris [1]."]))
    assert (result.input_tokens, result.output_tokens) == (10, 5)


def test_answer_turns_a_refusal_into_not_found_with_friendly_text():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    result = answer("q", [], FakeEmbedder(), store, FakeLLM(["NOT_IN_DOCUMENTS"]))
    assert result.found is False
    assert result.citations == []
    assert result.text == "I could not find the answer in your Documents."


def test_answer_treats_a_refusal_inside_other_text_as_not_found():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    result = answer("q", [], FakeEmbedder(), store, FakeLLM(["Sorry. NOT_IN_DOCUMENTS [1]"]))
    assert result.found is False
    assert result.citations == []
    assert result.text == "I could not find the answer in your Documents."


def test_answer_with_zero_hits_and_no_history_refuses_without_calling_the_llm():
    llm = FakeLLM([])
    result = answer("q", [], FakeEmbedder(), FakeVectorStore(), llm)
    assert result.found is False
    assert result.citations == []
    assert result.text == "I could not find the answer in your Documents."
    assert (result.input_tokens, result.output_tokens) == (0, 0)
    assert llm.calls == []


def test_answer_drops_a_marker_for_a_chunk_never_sent():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    result = answer("q", [], FakeEmbedder(), store, FakeLLM(["Paris [1]. Mars [7]."]))
    assert result.text == "Paris [1]. Mars."
    assert [hit.text for hit in result.citations] == ["Paris is the capital of France."]


def test_answer_gives_one_citation_for_a_repeated_marker():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    result = answer("q", [], FakeEmbedder(), store, FakeLLM(["Paris [1]. Capital [1]."]))
    assert result.text == "Paris [1]. Capital [1]."
    assert [hit.text for hit in result.citations] == ["Paris is the capital of France."]


def test_answer_without_markers_is_found_with_no_citations():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    result = answer("q", [], FakeEmbedder(), store, FakeLLM(["Paris is in France."]))
    assert result.found is True
    assert result.citations == []
    assert result.text == "Paris is in France."


def test_answer_lets_llm_error_propagate():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    with pytest.raises(LLMError, match="rate limited"):
        answer("q", [], FakeEmbedder(), store, FakeLLM([LLMError("rate limited")]))


def test_answer_without_history_skips_the_rewrite():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    llm = FakeLLM(["Paris [1]."])
    answer("capital of France?", [], FakeEmbedder(), store, llm)
    assert len(llm.calls) == 1


def test_answer_with_history_rewrites_using_the_earlier_turns():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    llm = FakeLLM(["What is the capital of France?", "Paris [1]."])
    history = [Turn(question="Tell me about France.", answer="France is in Europe.")]
    answer("what is its capital?", history, FakeEmbedder(), store, llm)
    assert len(llm.calls) == 2
    _, rewrite_prompt = llm.calls[0]
    assert "Tell me about France." in rewrite_prompt
    assert "France is in Europe." in rewrite_prompt
    assert "what is its capital?" in rewrite_prompt


def test_answer_searches_on_the_rewritten_question():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    embedder = FakeEmbedder()
    llm = FakeLLM(["What is the capital of France?", "Paris [1]."])
    history = [Turn(question="Tell me about France.", answer="France is in Europe.")]
    answer("what is its capital?", history, embedder, store, llm)
    assert embedder.calls == [("query", "What is the capital of France?")]


def test_answer_sends_the_rewritten_question_to_the_answer_call():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    llm = FakeLLM(["What is the capital of France?", "Paris [1]."])
    history = [Turn(question="Tell me about France.", answer="France is in Europe.")]
    answer("what is its capital?", history, FakeEmbedder(), store, llm)
    _, answer_prompt = llm.calls[1]
    assert "Question: What is the capital of France?" in answer_prompt
    assert "what is its capital?" not in answer_prompt


def test_answer_sends_only_the_last_six_turns_to_the_rewrite():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    llm = FakeLLM(["rewritten", "Paris [1]."])
    history = [Turn(question=f"question {n}?", answer=f"answer {n}.") for n in range(1, 9)]
    answer("and then?", history, FakeEmbedder(), store, llm)
    _, rewrite_prompt = llm.calls[0]
    assert "question 1?" not in rewrite_prompt
    assert "answer 2." not in rewrite_prompt
    for n in range(3, 9):
        assert f"question {n}?" in rewrite_prompt
        assert f"answer {n}." in rewrite_prompt


def test_answer_sums_tokens_over_the_rewrite_and_answer_calls():
    store = _seeded_store(("Paris is the capital of France.", "geo.pdf", 3))
    llm = FakeLLM(["What is the capital of France?", "Paris [1]."])
    history = [Turn(question="Tell me about France.", answer="France is in Europe.")]
    result = answer("what is its capital?", history, FakeEmbedder(), store, llm)
    assert (result.input_tokens, result.output_tokens) == (20, 10)


def test_answer_with_history_and_zero_hits_rewrites_but_skips_the_answer_call():
    llm = FakeLLM(["What is the capital of France?"])
    history = [Turn(question="Tell me about France.", answer="France is in Europe.")]
    result = answer("what is its capital?", history, FakeEmbedder(), FakeVectorStore(), llm)
    assert len(llm.calls) == 1
    assert result.found is False
    assert result.citations == []
    assert (result.input_tokens, result.output_tokens) == (10, 5)
