<!-- Published as GitHub issue #19: https://github.com/praveeensuresh/chat-with-you-docs/issues/19 -->

# Ticket 1: Ask a question in the browser, get an Answer

## Parent

Spec: Web chat with Citation chips (local) — #18.

## What to build

A person opens the chat page on `localhost:3000`, types a question, sees a "thinking"
indicator, and then sees the Answer text under the question. This is the tracer bullet: it
goes from the browser through `POST /answers` and `answer` to Claude and Qdrant and back.

- Prefactor first: the three adapter factories move from the command line module to one
  shared wiring module. The command line imports them by name. The CLI tests pass unchanged
  before any other change is made.
- A FastAPI lifespan hook builds the embedder, store and LLM once and warms the embedding
  model with one throw-away query. `ClaudeLLM` is built only when `anthropic_api_key` is set.
- The route receives the three adapters through FastAPI dependencies.
- `POST /answers` accepts `{question, history}` and returns `200` with `text`, `found`,
  `citations` (`document_name`, `page`, `text`, no `score`), `input_tokens` and
  `output_tokens`. A refusal is `200` with `found: false` (ADR-0008). `top_k` is the
  server default; a `top_k` field in the body has no effect.
- `askForAnswer` sends the request to `NEXT_PUBLIC_API_URL` and returns
  `{ok: true, answer}`. (The problem path comes in ticket 3.)
- The chat page replaces the starter page. Design it with the `impeccable` skill: one
  column, input fixed at the bottom, follows the system light or dark setting. The send
  control is disabled while a request is in flight. The Answer text shows as plain text in
  this ticket; markers such as `[1]` stay visible until ticket 4.

## Modules

- HTTP front door — `POST /answers` route (interface change). Test point: the FastAPI app
  through `TestClient` with `dependency_overrides` giving `FakeEmbedder`,
  `FakeVectorStore` and `FakeLLM`.
- Adapter wiring — shared factories (inside change). Test point: the existing CLI tests.
- Command line — `cli` (inside change). Test point: `CliRunner` with factories patched.
- Answer core — `answer` (no change).
- Frontend HTTP client — `askForAnswer` (new interface). Test point: the manual browser run;
  `pnpm lint` and `pnpm build` pass.
- Chat page — `/` route, `Home` (interface change). Test point: the manual browser run.

## Acceptance criteria

- [ ] Safety Floor: `cd backend && uv run pytest -q` runs before the change; the ticket records the result (85 passed expected).
- [ ] The factory move lands first, and `backend/tests/test_cli.py` passes unchanged after it.
- [ ] A matching question returns `200` with `text`, `found: true`, Citations with `document_name`, `page` and `text`, and both token counts. No Citation has `score`.
- [ ] A question with no matching Chunks returns `200` with `found: false` and the refusal sentence.
- [ ] The server's default `top_k` is used; a `top_k` field in the body has no effect.
- [ ] A `200` reply to a request with `Origin: http://localhost:3000` carries `access-control-allow-origin`.
- [ ] The embedding model is loaded before the first request is served.
- [ ] The page shows the question, a "thinking" indicator, then the Answer text. The send control is disabled while waiting.
- [ ] The page follows the system light or dark setting; the design was made with the `impeccable` skill.
- [ ] `pnpm lint` and `pnpm build` pass in the frontend.
- [ ] One manual run: ingest a real PDF, start the backend and the page, ask a real question, see a real Answer from Claude.
- [ ] Tests call each module only at its agreed test point.
- [ ] Old code is deleted: the three factory definitions in the command line module; the starter page content and the starter images in `public/` that only it uses.

## Safety Floor

Command: `cd backend && uv run pytest -q`

Result (2026-12-29, before any change): 85 passed in 20.41s.

## Blocked by

- None — can start immediately.
