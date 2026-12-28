import logging
from contextlib import asynccontextmanager
from http import HTTPStatus
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints
from starlette.exceptions import HTTPException

from app.config import settings
from app.pipeline.answer import Turn, answer
from app.pipeline.seams import LLM, Embedder, LLMError, StoreError, VectorStore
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


logger = logging.getLogger(__name__)


def problem(status: int, detail: str, headers: dict[str, str] | None = None) -> JSONResponse:
    title = "Unprocessable Content" if status == 422 else HTTPStatus(status).phrase
    return JSONResponse(
        {"type": "about:blank", "title": title, "status": status, "detail": detail},
        status_code=status,
        headers=headers,
        media_type="application/problem+json",
    )


_QUESTION_DETAIL = "Write a question of 1 to 2,000 characters."
_LIMIT_DETAILS = {
    ("question", "string_too_short"): _QUESTION_DETAIL,
    ("question", "string_too_long"): _QUESTION_DETAIL,
    ("history", "too_long"): "Send at most 6 Turns of history.",
    ("turn", "string_too_long"): "Keep each Turn question and answer to at most 4,000 characters.",
}
_TURN_SHAPE_DETAIL = 'Give each Turn a "question" and an "answer" string.'
_BODY_DETAIL = 'Send a JSON body with a "question" and a "history" list.'
_HTTP_DETAILS = {
    404: "This path does not exist. Send questions to POST /answers.",
    405: "This path does not accept this method. Check the Allow header.",
}


@app.exception_handler(RequestValidationError)
def on_invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    error = exc.errors()[0]
    loc = error["loc"]
    field = loc[1] if len(loc) > 1 else None
    if field == "history" and len(loc) > 2:
        field = "turn"
    fallback = _TURN_SHAPE_DETAIL if field == "turn" else _BODY_DETAIL
    return problem(422, _LIMIT_DETAILS.get((field, error["type"]), fallback))


@app.exception_handler(HTTPException)
def on_http_error(request: Request, exc: HTTPException) -> JSONResponse:
    detail = _HTTP_DETAILS.get(exc.status_code, "Check the request and try again.")
    return problem(exc.status_code, detail, exc.headers)


def get_embedder(request: Request) -> Embedder:
    return request.app.state.embedder


def get_store(request: Request) -> VectorStore:
    return request.app.state.store


def get_llm(request: Request) -> LLM | None:
    return request.app.state.llm


class TurnIn(BaseModel):
    question: str = Field(max_length=4000)
    answer: str = Field(max_length=4000)


class AnswerRequest(BaseModel):
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]
    history: list[TurnIn] = Field(default=[], max_length=6)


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


@app.post("/answers", response_model=AnswerReply)
def post_answer(
    body: AnswerRequest,
    embedder: Annotated[Embedder, Depends(get_embedder)],
    store: Annotated[VectorStore, Depends(get_store)],
    llm: Annotated[LLM | None, Depends(get_llm)],
) -> AnswerReply | JSONResponse:
    if llm is None:
        return problem(
            503,
            "The Anthropic API key is not set. Set ANTHROPIC_API_KEY in backend/.env "
            "and restart the server.",
        )
    history = [
        Turn(question=turn.question, answer=turn.answer) for turn in body.history
    ]
    try:
        result = answer(body.question, history, embedder, store, llm)
    except LLMError:
        logger.exception("Claude call failed")
        return problem(502, "Claude did not answer. Try again in a moment.")
    except StoreError:
        logger.exception("Vector store failed")
        return problem(503, "The document store is not reachable. Try again in a moment.")
    except Exception:
        logger.exception("Answer failed")
        return problem(
            500,
            "Something went wrong on the server. Try again; if it keeps failing, "
            "check the server log.",
        )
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
