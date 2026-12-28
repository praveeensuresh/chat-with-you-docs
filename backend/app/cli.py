from __future__ import annotations

import readline

import typer

from app.config import settings
from app.pipeline.adapters import ClaudeLLM, E5Embedder, QdrantStore
from app.pipeline.answer import Turn
from app.pipeline.answer import answer as _answer
from app.pipeline.ingest import ingest as _ingest
from app.pipeline.search import DEFAULT_TOP_K
from app.pipeline.search import search as _search

app = typer.Typer()


def _make_embedder() -> E5Embedder:
    return E5Embedder(settings.embedding_model)


def _make_store() -> QdrantStore:
    return QdrantStore(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
        collection=settings.qdrant_collection,
    )


def _make_llm() -> ClaudeLLM:
    return ClaudeLLM(
        api_key=settings.anthropic_api_key,
        model=settings.answer_model,
        max_tokens=settings.answer_max_tokens,
    )


def _trim(text: str, limit: int = 200) -> str:
    return text if len(text) <= limit else text[:limit] + "..."


@app.command()
def ingest(pdf: str = typer.Argument(..., help="Path to the PDF file to ingest")) -> None:
    try:
        embedder = _make_embedder()
        store = _make_store()
        count, name = _ingest(pdf, embedder, store)
    except Exception as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    typer.echo(f"Stored {count} chunks from '{name}'")


@app.command()
def search(
    question: str = typer.Argument(..., help="Question to search for"),
    top_k: int = typer.Option(DEFAULT_TOP_K, "--top-k", help="Maximum number of results to return"),
) -> None:
    try:
        hits = _search(question, _make_embedder(), _make_store(), top_k=top_k)
    except Exception as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    if not hits:
        typer.echo("No results found.")
        return
    for hit in hits:
        typer.echo(f"[{hit.document_name}, page {hit.page}] {hit.text}")


@app.command()
def reset() -> None:
    try:
        _make_store().clear()
    except Exception as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    typer.echo("Store cleared.")


@app.command()
def chat(
    top_k: int = typer.Option(DEFAULT_TOP_K, "--top-k", help="Maximum number of Chunks to send"),
) -> None:
    if not settings.anthropic_api_key:
        typer.echo("ANTHROPIC_API_KEY is not set.", err=True)
        raise typer.Exit(1)
    try:
        embedder, store, llm = _make_embedder(), _make_store(), _make_llm()
    except Exception as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    history: list[Turn] = []
    while True:
        try:
            question = input("> ").strip()
        except EOFError:
            break
        if question == "exit":
            break
        if not question:
            continue
        try:
            result = _answer(question, history, embedder, store, llm, top_k=top_k)
        except Exception as exc:
            typer.echo(str(exc), err=True)
            continue
        typer.echo(result.text)
        for number, hit in enumerate(result.citations, start=1):
            typer.echo(f"[{number}] {hit.document_name}, page {hit.page}: {_trim(hit.text)}")
        typer.echo(f"Tokens: {result.input_tokens} in, {result.output_tokens} out")
        history.append(Turn(question=question, answer=result.text))


if __name__ == "__main__":
    app()
