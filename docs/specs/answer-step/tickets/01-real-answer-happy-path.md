# Ticket 1: Ask a real question, get a real Answer

The thinnest complete path from a question to a Grounded answer, using the real Claude
API on day one. Source spec: `docs/specs/answer-step/grounded-answer-with-citations.md`
(GitHub issue #6). Follows ADR-0005 (seams), ADR-0007 (LangGraph), ADR-0009 (Citations),
ADR-0011 (LLM seam, one model).

## Parent

Spec: Grounded answer with Citations (CLI chat) — GitHub issue #6.

## What to build

A person ingests a real PDF, runs `chat`, types a question, and reads an Answer written
only from that Document, with the Citations printed below it. Happy path only — the
Document holds the answer and the model behaves.

Behaviour it makes work:

- A third front door, `answer`, beside `ingest` and `search`. It takes the question, the
  recent Turns, the three seams and a result count, and returns an Answer.
- An LLM seam with one job: take a prompt, return the reply text and the token counts.
  Two things fill it — the real Claude adapter and an in-memory fake with scripted
  replies that records every prompt it was given.
- The Answer is a plain dataclass carrying `text`, `citations`, `found`, `tokens_in` and
  `tokens_out`. A Citation is an existing Hit, not a new type. No LangGraph state object
  and no Anthropic type is ever returned.
- Inside `answer`, a LangGraph graph runs the path: search for Chunks, number them from 1
  in the prompt with their Document name and page, call Claude, read the markers back,
  build the Citations from the Hits that were marked. Straight line, no branches yet.
- Two settings, `answer_model` and `answer_max_tokens`. `anthropic_api_key` becomes
  required to run this path.
- A `chat` command: read a question, print the Answer, print each Citation as Document
  name, page and Chunk text. The loop ends on `exit`.
- `langchain-anthropic` is removed from the backend dependencies. It is the LangChain
  model wrapper that ADR-0011 rejected, it is unused, and leaving it declared invites a
  shortcut past the decision.

Explicitly **not** in this ticket, so the session stays one job: the refusal marker, the
empty-store short-circuit, unknown-marker handling, the token usage line, Citation
trimming, and follow-up questions.

Tested through the `answer` front door with the fake embedder, fake store and fake Claude
injected. The real Claude adapter is unit tested by patching the Anthropic client — no
network, no cost — the same way Week 1 tests its real adapters.

## Acceptance criteria

- [ ] `answer` returns an Answer whose text is the model's reply and whose Citations are
      only the Chunks whose numbers the reply marked.
- [ ] The prompt given to the LLM seam contains each Chunk numbered from 1, with its
      Document name and page. Assertions check the prompt contains those facts, never its
      exact wording.
- [ ] `top_k` is honoured when passed, and defaults to 5.
- [ ] The token counts from the reply appear on the Answer.
- [ ] The Answer is a plain dataclass; nothing LangGraph or Anthropic crosses the front
      door.
- [ ] The real Claude adapter sends the configured model and token ceiling, and reads the
      reply text and token counts from the right fields, proved with a patched client.
- [ ] `chat` runs against a real ingested PDF with a real API key and prints an Answer
      with Citations naming a real page. This is the proof the ticket exists for.
- [ ] `langchain-anthropic` no longer appears in the backend dependencies and the suite
      still passes.

## Blocked by

- None — can start immediately.
