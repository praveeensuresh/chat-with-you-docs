<!-- Published as GitHub issue #13: https://github.com/praveeensuresh/chat-with-you-docs/issues/13 -->

# Ticket 2: Make the Answer honest

## Parent

Spec: Grounded answer with Citations (CLI chat) — #11.

## What to build

The Answer tells the truth in every edge case, and failures are loud. Follows ADR-0008,
ADR-0009 and ADR-0011.

- A reply containing `NOT_IN_DOCUMENTS` returns `found` false, empty Citations, and the
  text "I could not find the answer in your Documents."
- Zero Hits return the same refusal without calling the LLM.
- A marker pointing at a Chunk that was never sent is dropped from the Citations and from
  the text.
- A repeated marker gives one Citation.
- A reply with no markers returns `found` true with an empty Citation list.
- `ClaudeLLM` turns any Anthropic exception into `LLMError`, chained to the original.
  `answer` does not catch it.
- `chat` prints any turn error to standard error and keeps the session open.

## Modules

- Answer core — `answer` (inside change). Test point: `answer` with fakes injected.
- LLM seam — `ClaudeLLM` (inside change). Test point: its own interface with the Anthropic
  client patched.
- Command line — `chat` (inside change). Test point: `CliRunner` with factories patched.

## Acceptance criteria

- [x] Refusal marker → `found` false, empty Citations, friendly text with no marker in it.
- [x] Zero Hits and no history → `found` false, and `FakeLLM.calls` is empty.
- [x] An invalid marker is dropped from Citations and text.
- [x] A repeated marker gives one Citation.
- [x] No markers → `found` true, empty Citations, text unchanged.
- [x] `LLMError` raised by the fake propagates out of `answer`.
- [x] `ClaudeLLM` raises `LLMError` for an Anthropic exception, chained to the original.
- [x] `chat` prints the error to standard error and reads the next line.
- [x] Tests call each module only at its agreed test point; no test calls graph nodes.
- [x] Old code is deleted: none named by the spec.

## Safety floor

- Before changes: `cd backend && uv run pytest -q` → 67 passed.
- After changes: `cd backend && uv run pytest -q` → 75 passed; `uv run ruff check .` clean.

## Blocked by

- #12 — Ticket 1: Ask a real question, get a real Answer.
