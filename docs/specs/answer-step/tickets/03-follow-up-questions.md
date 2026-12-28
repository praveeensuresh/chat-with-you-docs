<!-- Published as GitHub issue #14: https://github.com/praveeensuresh/chat-with-you-docs/issues/14 -->

# Ticket 3: Follow-up questions

## Parent

Spec: Grounded answer with Citations (CLI chat) — #11.

## What to build

The `chat` session becomes a conversation. A person asks "what about the second one?" and
the search runs on a Rewritten question that stands on its own. Follows ADR-0010 and
ADR-0007 (the rewrite conditional edge).

- When `history` is not empty, `answer` first asks the LLM to turn the question into a
  Rewritten question, using only the last 6 Turns, and the search runs on that.
- When `history` is empty, the rewrite step is skipped.
- With history and zero Hits, the rewrite still runs; only the answer call is skipped.
- Token counts on the Answer are summed over every LLM call in the turn.
- `chat` appends a `Turn` (question and answer text only) after each Answer and passes the
  Turns to the next call. The loop keeps every Turn; `answer` reads only the last 6.

## Modules

- Answer core — `answer` (inside change). Test point: `answer` with fakes injected.
- Command line — `chat` (inside change). Test point: `CliRunner` with factories patched.

## Acceptance criteria

- [x] No history → the rewrite step does not run (one entry in `FakeLLM.calls`).
- [x] History → the rewrite runs, and its prompt contains the earlier Turns.
- [x] The search runs on the Rewritten question, not the raw follow-up.
- [x] Only the last 6 Turns reach the rewrite prompt.
- [x] History with zero Hits → rewrite runs, answer call skipped, `found` false.
- [x] Token counts are summed over the rewrite and answer calls.
- [x] `chat` passes earlier Turns to the next question.
- [x] Tests call each module only at its agreed test point; no test calls graph nodes.
- [x] Old code is deleted: none named by the spec.

## Safety floor

- Before changes: `cd backend && uv run pytest -q` → 75 passed.
- After changes: `cd backend && uv run pytest -q` → 82 passed; `uv run ruff check .` clean.

## Blocked by

- #13 — Ticket 2: Make the Answer honest.
