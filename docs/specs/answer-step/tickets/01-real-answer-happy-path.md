<!-- Published as GitHub issue #12: https://github.com/praveeensuresh/chat-with-you-docs/issues/12 -->

# Ticket 1: Ask a real question, get a real Answer

## Parent

Spec: Grounded answer with Citations (CLI chat) — #11.

## What to build

The thinnest complete path from a question to a Grounded answer, using the real Claude on
day one. A person runs `chat`, types a question, and sees an Answer with numbered
Citations (Document name, page, Chunk text trimmed to about 200 characters) and the tokens
the turn used. Follows ADR-0005, ADR-0007, ADR-0009 and ADR-0011.

- `Settings` gains `answer_model` (default `claude-sonnet-5-5`) and `answer_max_tokens`
  (default 1024).
- The LLM seam is added with both adapters: `ClaudeLLM` (real) and `FakeLLM` (scripted
  replies, records every `(system, prompt)` pair as `calls`, raises when its script runs out).
- `answer` is added with its full interface from the spec — including `history` and the
  `Answer` token fields — so later tickets change only its implementation. In this ticket
  it searches, numbers the Hits in the prompt with Document name and page, puts the
  grounding rule and marker instructions in the system prompt, calls the LLM once, and maps
  valid `[n]` markers to Citations, renumbered to Citation order. `history` is accepted but
  not yet used.
- The answer path is a LangGraph graph held inside `answer`; no LangGraph or Anthropic type
  leaves it.
- `chat [--top-k N]` builds the real adapters, exits 1 with a message when
  `anthropic_api_key` is empty, loops over input lines, prints the Answer, and ends on
  `exit` or end of input.

## Modules

- Answer core — `answer`. Test point: `answer` with `FakeEmbedder`, `FakeVectorStore` and
  `FakeLLM` injected.
- LLM seam — `LLM`, `ClaudeLLM`, `FakeLLM`. Test point: `FakeLLM` through `answer`;
  `ClaudeLLM` at its own interface with the Anthropic client patched.
- Command line — `chat`. Test point: the Typer app through `CliRunner`, factory functions
  patched to return fakes.
- Settings. Test point: through the `chat` and `ClaudeLLM` tests.

## Acceptance criteria

- [x] Safety Floor: the project's test command runs before the change; the ticket records
      the command and the result (55 passed at spec time).
      Run before the change: `cd backend && uv run pytest -q` gave `55 passed in 26.07s`.
- [x] Matching Chunks return an Answer whose Citations are only the marked Hits, in order of
      first marker, with markers in the text renumbered to match.
- [x] The answer prompt contains each numbered Chunk with its Document name and page
      (asserted by content, never exact wording).
- [x] `top_k` is honoured when passed; default is 5.
- [x] Token counts from the reply appear on the Answer.
- [x] `ClaudeLLM` sends the configured model, `max_tokens`, system and user prompt, and
      reads the text and both token counts from the reply.
- [x] `chat` prints the text, numbered Citations trimmed to about 200 characters, and the
      token counts; exits 1 with a message when the API key is empty; exits 0 on `exit`
      and on end of input.
- [x] One manual run against a real Document and the real Claude proves `claude-sonnet-5-5`
      is accepted by the installed `anthropic` client. Record the result in the PR.
      passed 2026-12-29: a 2-page test PDF, grounded answer with `[1]` Citation, follow-up
      rewrite, refusal for a missing fact; largest reply 123 of 1024 output tokens, none cut off.
- [x] Tests call each module only at its agreed test point; no test calls graph nodes.
- [x] Old code is deleted: none named by the spec.

## Blocked by

None — can start immediately.
