from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import settings
from app.pipeline.answer import Turn, answer
from app.pipeline.seams import LLM, Embedder, VectorStore
from app.wiring import make_embedder, make_llm, make_store


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.embedder = make_embedder()
    app.state.embedder.embed_query("warm up")
    app.state.store = make_store()
    app.state.llm = make_llm() if settings.anthropic_api_key else None
    yield


app = FastAPI(title="Chat With Your Docs API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_embedder(request: Request) -> Embedder:
    return request.app.state.embedder


def get_store(request: Request) -> VectorStore:
    return request.app.state.store


def get_llm(request: Request) -> LLM | None:
    return request.app.state.llm


class TurnIn(BaseModel):
    question: str
    answer: str


class AnswerRequest(BaseModel):
    question: str
    history: list[TurnIn] = []


class CitationOut(BaseModel):
    document_name: str
    page: int
    text: str


class AnswerReply(BaseModel):
    text: str
    found: bool
    citations: list[CitationOut]
    input_tokens: int
    output_tokens: int


@app.get("/health")
def health():
    return {"status": "ok", "embedding_model": settings.embedding_model}


@app.post("/answers")
def post_answer(
    body: AnswerRequest,
    embedder: Annotated[Embedder, Depends(get_embedder)],
    store: Annotated[VectorStore, Depends(get_store)],
    llm: Annotated[LLM, Depends(get_llm)],
) -> AnswerReply:
    history = [
        Turn(question=turn.question, answer=turn.answer) for turn in body.history
    ]
    result = answer(body.question.strip(), history, embedder, store, llm)
    return AnswerReply(
        text=result.text,
        found=result.found,
        citations=[
            CitationOut(document_name=hit.document_name, page=hit.page, text=hit.text)
            for hit in result.citations
        ],
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
    )
