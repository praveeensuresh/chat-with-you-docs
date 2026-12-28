from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.pipeline.seams import LLM, Embedder, Hit, VectorStore
from app.pipeline.search import DEFAULT_TOP_K, search

_SYSTEM_PROMPT = (
    "You answer questions using only the numbered Chunks the user gives you. "
    "Cite every fact with the number of its Chunk in square brackets, for example [2]. "
    "Use one number per bracket. "
    "If the Chunks do not contain the answer, reply with NOT_IN_DOCUMENTS and nothing else."
)
_REWRITE_SYSTEM_PROMPT = (
    "You rewrite a follow-up question so that it stands on its own. "
    "Use the earlier conversation only to resolve what the question refers to. "
    "Reply with the rewritten question and nothing else."
)
_HISTORY_WINDOW = 6
_MARKER = re.compile(r"(\s*)\[(\d+)\]")
_REFUSAL_MARKER = "NOT_IN_DOCUMENTS"
_REFUSAL_TEXT = "I could not find the answer in your Documents."


@dataclass
class Turn:
    question: str
    answer: str


@dataclass
class Answer:
    text: str
    citations: list[Hit]
    found: bool
    input_tokens: int
    output_tokens: int


class _State(TypedDict, total=False):
    question: str
    history: list[Turn]
    embedder: Embedder
    store: VectorStore
    llm: LLM
    top_k: int
    input_tokens: int
    output_tokens: int
    hits: list[Hit]
    result: Answer


def _rewrite(state: _State) -> _State:
    conversation = "\n".join(
        f"Question: {turn.question}\nAnswer: {turn.answer}"
        for turn in state["history"][-_HISTORY_WINDOW:]
    )
    prompt = f"Conversation:\n{conversation}\n\nFollow-up question: {state['question']}"
    reply = state["llm"].complete(_REWRITE_SYSTEM_PROMPT, prompt)
    return {
        "question": reply.text.strip(),
        "input_tokens": state["input_tokens"] + reply.input_tokens,
        "output_tokens": state["output_tokens"] + reply.output_tokens,
    }


def _route_from_start(state: _State) -> str:
    return "rewrite" if state["history"] else "retrieve"


def _retrieve(state: _State) -> _State:
    return {
        "hits": search(state["question"], state["embedder"], state["store"], top_k=state["top_k"])
    }


def _build_prompt(question: str, hits: list[Hit]) -> str:
    chunks = "\n".join(
        f"[{number}] {hit.document_name}, page {hit.page}: {hit.text}"
        for number, hit in enumerate(hits, start=1)
    )
    return f"Chunks:\n{chunks}\n\nQuestion: {question}"


def _cite(text: str, hits: list[Hit]) -> tuple[str, list[Hit]]:
    positions: dict[int, int] = {}

    def renumber(match: re.Match[str]) -> str:
        number = int(match.group(2))
        if not 1 <= number <= len(hits):
            return ""
        positions.setdefault(number, len(positions) + 1)
        return f"{match.group(1)}[{positions[number]}]"

    renumbered = _MARKER.sub(renumber, text)
    return renumbered, [hits[number - 1] for number in positions]


def _generate(state: _State) -> _State:
    hits = state["hits"]
    reply = state["llm"].complete(_SYSTEM_PROMPT, _build_prompt(state["question"], hits))
    input_tokens = state["input_tokens"] + reply.input_tokens
    output_tokens = state["output_tokens"] + reply.output_tokens
    if _REFUSAL_MARKER in reply.text:
        return _refuse({"input_tokens": input_tokens, "output_tokens": output_tokens})
    text, citations = _cite(reply.text, hits)
    return {
        "result": Answer(
            text=text,
            citations=citations,
            found=True,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
    }


def _refuse(state: _State) -> _State:
    return {
        "result": Answer(
            text=_REFUSAL_TEXT,
            citations=[],
            found=False,
            input_tokens=state["input_tokens"],
            output_tokens=state["output_tokens"],
        )
    }


def _route_after_retrieve(state: _State) -> str:
    return "generate" if state["hits"] else "refuse"


_graph = StateGraph(_State)
_graph.add_node("retrieve", _retrieve)
_graph.add_node("generate", _generate)
_graph.add_node("refuse", _refuse)
_graph.add_node("rewrite", _rewrite)
_graph.add_conditional_edges(START, _route_from_start, ["rewrite", "retrieve"])
_graph.add_edge("rewrite", "retrieve")
_graph.add_conditional_edges("retrieve", _route_after_retrieve, ["generate", "refuse"])
_graph.add_edge("generate", END)
_graph.add_edge("refuse", END)
_answer_graph = _graph.compile()


def answer(
    question: str,
    history: list[Turn],
    embedder: Embedder,
    store: VectorStore,
    llm: LLM,
    top_k: int = DEFAULT_TOP_K,
) -> Answer:
    state = _answer_graph.invoke(
        {
            "question": question,
            "history": history,
            "embedder": embedder,
            "store": store,
            "llm": llm,
            "top_k": top_k,
            "input_tokens": 0,
            "output_tokens": 0,
        }
    )
    return state["result"]
