from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from app.cli import app
from app.pipeline.fakes import FakeEmbedder, FakeLLM, FakeVectorStore
from app.pipeline.seams import Chunk, ChunkPayload, LLMError

runner = CliRunner()


def _make_seeded_store(text: str, document_name: str, page: int) -> FakeVectorStore:
    embedder = FakeEmbedder()
    store = FakeVectorStore()
    vector = embedder.embed_passages([text])[0]
    chunk = Chunk(
        id="seed-id-0",
        vector=vector,
        payload=ChunkPayload(
            text=text,
            document_name=document_name,
            page=page,
            document_id=document_name,
            chunk_index=0,
        ),
    )
    store.upsert([chunk])
    return store


# --- ingest command ---


def test_cli_ingest_prints_chunk_count_and_document_name(make_pdf):
    pdf = make_pdf(["hello world " * 50], "report.pdf")
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=FakeVectorStore()
    ):
        result = runner.invoke(app, ["ingest", str(pdf)])
    assert result.exit_code == 0
    assert "report.pdf" in result.output
    assert "Stored" in result.output


def test_cli_ingest_prints_zero_chunks_for_empty_pdf(make_pdf):
    pdf = make_pdf([""], "empty.pdf")
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=FakeVectorStore()
    ):
        result = runner.invoke(app, ["ingest", str(pdf)])
    assert result.exit_code == 0
    assert "0" in result.output
    assert "empty.pdf" in result.output


def test_cli_ingest_missing_pdf_exits_nonzero():
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=FakeVectorStore()
    ):
        result = runner.invoke(app, ["ingest", "/tmp/does_not_exist_at_all.pdf"])
    assert result.exit_code != 0


def test_cli_ingest_non_pdf_file_exits_nonzero(tmp_path):
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("some text")
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=FakeVectorStore()
    ):
        result = runner.invoke(app, ["ingest", str(txt_file)])
    assert result.exit_code != 0


# --- search command ---


def test_cli_search_prints_hits_with_document_name_page_and_text():
    store = _make_seeded_store("Paris is the capital of France", "report.pdf", page=2)
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=store
    ):
        result = runner.invoke(app, ["search", "capital city"])
    assert result.exit_code == 0
    assert "report.pdf" in result.output
    assert "page 2" in result.output
    assert "Paris is the capital of France" in result.output


def test_cli_search_prints_no_results_message_when_store_is_empty():
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=FakeVectorStore()
    ):
        result = runner.invoke(app, ["search", "anything"])
    assert result.exit_code == 0
    assert "No results" in result.output


def test_cli_search_honors_top_k_flag():
    embedder = FakeEmbedder()
    store = FakeVectorStore()
    for i in range(5):
        text = f"chunk number {i}"
        vector = embedder.embed_passages([text])[0]
        store.upsert(
            [
                Chunk(
                    id=f"id-{i}",
                    vector=vector,
                    payload=ChunkPayload(
                        text=text,
                        document_name="doc.pdf",
                        page=1,
                        document_id="doc.pdf",
                        chunk_index=i,
                    ),
                )
            ]
        )
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=store
    ):
        result = runner.invoke(app, ["search", "chunk", "--top-k", "2"])
    assert result.exit_code == 0
    hit_lines = [line for line in result.output.splitlines() if "[doc.pdf" in line]
    assert len(hit_lines) == 2


# --- reset command ---


def test_cli_reset_prints_confirmation():
    store = FakeVectorStore()
    with patch("app.cli._make_store", return_value=store):
        result = runner.invoke(app, ["reset"])
    assert result.exit_code == 0
    assert "cleared" in result.output.lower()


def test_cli_reset_calls_store_clear():
    store = FakeVectorStore()
    with patch("app.cli._make_store", return_value=store):
        runner.invoke(app, ["reset"])
    assert ("clear",) in store.calls


def test_cli_search_top_k_larger_than_stored_returns_all_hits():
    store = _make_seeded_store("some text about a topic", "doc.pdf", page=1)
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=store
    ):
        result = runner.invoke(app, ["search", "topic", "--top-k", "100"])
    assert result.exit_code == 0
    hit_lines = [line for line in result.output.splitlines() if "[doc.pdf" in line]
    assert len(hit_lines) == 1


def test_cli_search_infrastructure_error_exits_nonzero():
    broken_store = MagicMock()
    broken_store.search.side_effect = RuntimeError("Qdrant unreachable")
    with patch("app.cli._make_embedder", return_value=FakeEmbedder()), patch(
        "app.cli._make_store", return_value=broken_store
    ):
        result = runner.invoke(app, ["search", "anything"])
    assert result.exit_code != 0


def test_cli_reset_infrastructure_error_exits_nonzero():
    broken_store = MagicMock()
    broken_store.clear.side_effect = RuntimeError("Qdrant unreachable")
    with patch("app.cli._make_store", return_value=broken_store):
        result = runner.invoke(app, ["reset"])
    assert result.exit_code != 0


# --- chat command ---


def _chat(store: FakeVectorStore, llm: FakeLLM, stdin: str, args: list[str] | None = None):
    with (
        patch("app.cli.settings.anthropic_api_key", "test-key"),
        patch("app.cli._make_embedder", return_value=FakeEmbedder()),
        patch("app.cli._make_store", return_value=store),
        patch("app.cli._make_llm", return_value=llm),
    ):
        return runner.invoke(app, ["chat", *(args or [])], input=stdin)


def test_cli_chat_prints_answer_citations_and_token_counts():
    long_text = "Paris is the capital of France. " + "x" * 400
    store = _make_seeded_store(long_text, "geo.pdf", 7)
    result = _chat(store, FakeLLM(["Paris is the capital [1]."]), "capital?\nexit\n")
    assert result.exit_code == 0
    assert "Paris is the capital [1]." in result.output
    citation_line = next(line for line in result.output.splitlines() if "geo.pdf" in line)
    assert "1" in citation_line and "7" in citation_line
    assert "Paris is the capital of France." in citation_line
    assert len(citation_line) < 260
    assert "10" in result.output and "5" in result.output


def test_cli_chat_answers_each_line_until_end_of_input():
    store = _make_seeded_store("Paris is the capital of France.", "geo.pdf", 1)
    llm = FakeLLM(["first answer", "two rewritten", "second answer"])
    result = _chat(store, llm, "one\n\ntwo\n")
    assert result.exit_code == 0
    assert "first answer" in result.output
    assert "second answer" in result.output
    assert len(llm.calls) == 3


def test_cli_chat_stops_on_exit():
    store = _make_seeded_store("Paris is the capital of France.", "geo.pdf", 1)
    llm = FakeLLM(["only answer"])
    result = _chat(store, llm, "one\nexit\ntwo\n")
    assert result.exit_code == 0
    assert len(llm.calls) == 1


def test_cli_chat_honors_top_k_flag():
    store = _make_seeded_store("Paris is the capital of France.", "geo.pdf", 1)
    result = _chat(store, FakeLLM(["a"]), "q\nexit\n", ["--top-k", "2"])
    assert result.exit_code == 0
    assert ("search", 2) in store.calls


def test_cli_chat_exits_one_with_message_when_api_key_is_empty():
    with (
        patch("app.cli.settings.anthropic_api_key", ""),
        patch("app.cli._make_embedder") as make_embedder,
        patch("app.cli._make_store") as make_store,
        patch("app.cli._make_llm") as make_llm,
    ):
        result = runner.invoke(app, ["chat"], input="q\n")
    assert result.exit_code == 1
    assert "ANTHROPIC_API_KEY" in result.stderr
    make_embedder.assert_not_called()
    make_store.assert_not_called()
    make_llm.assert_not_called()


def test_cli_chat_prints_a_turn_error_to_stderr_and_reads_the_next_line():
    store = _make_seeded_store("Paris is the capital of France.", "geo.pdf", 1)
    llm = FakeLLM([LLMError("rate limited"), "second answer"])
    result = _chat(store, llm, "one\ntwo\n")
    assert result.exit_code == 0
    assert "rate limited" in result.stderr
    assert "second answer" in result.stdout
    assert len(llm.calls) == 2


def test_cli_chat_passes_earlier_turns_to_the_next_question():
    store = _make_seeded_store("Paris is the capital of France.", "geo.pdf", 1)
    llm = FakeLLM(["France is in Europe.", "What is the capital of France?", "Paris."])
    result = _chat(store, llm, "tell me about France\nwhat is its capital?\n")
    assert result.exit_code == 0
    assert "Paris." in result.stdout
    _, rewrite_prompt = llm.calls[1]
    assert "tell me about France" in rewrite_prompt
    assert "France is in Europe." in rewrite_prompt


def test_cli_chat_sends_the_answer_model_and_max_tokens_from_settings():
    store = _make_seeded_store("Paris is the capital of France.", "geo.pdf", 1)
    client = MagicMock()
    client.messages.create.return_value.content = [MagicMock(type="text", text="Paris [1].")]
    client.messages.create.return_value.usage.input_tokens = 1
    client.messages.create.return_value.usage.output_tokens = 1
    with (
        patch("app.cli.settings.anthropic_api_key", "test-key"),
        patch("app.cli.settings.answer_model", "claude-from-settings"),
        patch("app.cli.settings.answer_max_tokens", 77),
        patch("app.cli._make_embedder", return_value=FakeEmbedder()),
        patch("app.cli._make_store", return_value=store),
        patch("app.pipeline.adapters.Anthropic", return_value=client),
    ):
        result = runner.invoke(app, ["chat"], input="capital?\n")
    assert result.exit_code == 0
    _, kwargs = client.messages.create.call_args
    assert kwargs["model"] == "claude-from-settings"
    assert kwargs["max_tokens"] == 77


# --- module entry point ---

def test_running_the_module_lists_the_commands():
    result = subprocess.run(
        [sys.executable, "-m", "app.cli", "--help"],
        cwd=Path(__file__).resolve().parent.parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "ingest" in result.stdout
    assert "search" in result.stdout
    assert "reset" in result.stdout
    assert "chat" in result.stdout

