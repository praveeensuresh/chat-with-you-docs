from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.pipeline.seams import LLM, Embedder, Hit, VectorStore
from app.pipeline.search import search

_SYSTEM_PROMPT = (
    "You answer questions using only the numbered Chunks the user gives you. "
    "Cite every fact with the number of its Chunk in square brackets, for example [2]. "
    "Use one number per bracket. "
    "If the Chunks do not contain the answer, reply with NOT_IN_DOCUMENTS and nothing else."
)
_MARKER = re.compile(r"\[(\d+)\]")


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
    embedder: Embedder
    store: VectorStore
    llm: LLM
    top_k: int
    hits: list[Hit]
    result: Answer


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
        number = int(match.group(1))
        if not 1 <= number <= len(hits):
            return match.group(0)
        positions.setdefault(number, len(positions) + 1)
        return f"[{positions[number]}]"

    renumbered = _MARKER.sub(renumber, text)
    return renumbered, [hits[number - 1] for number in positions]


def _generate(state: _State) -> _State:
    hits = state["hits"]
    reply = state["llm"].complete(_SYSTEM_PROMPT, _build_prompt(state["question"], hits))
    text, citations = _cite(reply.text, hits)
    return {
        "result": Answer(
            text=text,
            citations=citations,
            found=True,
            input_tokens=reply.input_tokens,
            output_tokens=reply.output_tokens,
        )
    }


_graph = StateGraph(_State)
_graph.add_node("retrieve", _retrieve)
_graph.add_node("generate", _generate)
_graph.add_edge(START, "retrieve")
_graph.add_edge("retrieve", "generate")
_graph.add_edge("generate", END)
_answer_graph = _graph.compile()


def answer(
    question: str,
    history: list[Turn],
    embedder: Embedder,
    store: VectorStore,
    llm: LLM,
    top_k: int = 5,
) -> Answer:
    state = _answer_graph.invoke(
        {"question": question, "embedder": embedder, "store": store, "llm": llm, "top_k": top_k}
    )
    return state["result"]
