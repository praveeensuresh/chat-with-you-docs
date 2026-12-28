<!-- Published as GitHub issue #21: https://github.com/praveeensuresh/chat-with-you-docs/issues/21 -->

# Ticket 3: Honest failures: problem details from the backend to the page

## Parent

Spec: Web chat with Citation chips (local) — #18.

## What to build

Every failure is loud, standard and readable in the page. A refusal is never a failure, and a
failure never looks like a refusal (ADR-0008, ADR-0011).

- `QdrantStore` raises the new `StoreError` (seams module, beside `LLMError`) from
  `upsert`, `delete_by_document`, `search` and `clear`, chained to the Qdrant client's
  exception. Construction is unchanged.
- Request limits: question 1–2,000 characters after trimming; at most 6 Turns; each Turn field
  at most 4,000 characters. A breach returns `422` (RFC 9110 §15.5.21).
- Status mapping: `LLMError` → `502` (RFC 9110 §15.6.3); missing API key or `StoreError` →
  `503` (§15.6.4); any other exception → `500` (§15.6.1).
- Every error reply, including validation errors, `404` and `405`, is
  `application/problem+json` (RFC 9457 §3): `type: "about:blank"`, `title` the status
  phrase (§4.2.1), `status` equal to the response status (§3.1.2), and a `detail` that tells
  the person what to do and holds no exception text (§3.1.4, §5).
- Errors from `answer` become problem replies inside the route, so the CORS layer adds its
  headers.
- `askForAnswer` returns `{ok: false, problem}` for a problem reply, and a problem titled
  "Network error" when no reply arrives. It never throws.
- The page shows the problem `title` and `detail` under the question, keeps the typed
  question, offers "Try again", and adds no Turn.

## Modules

- Store seam — `VectorStore` errors, `QdrantStore`, `StoreError` (interface change). Test
  point: `QdrantStore` at its own interface with the Qdrant client patched.
- HTTP front door — `POST /answers` route (interface change: limits and error replies). Test
  point: `TestClient` with `dependency_overrides`.
- Frontend HTTP client — `askForAnswer` (interface change: the problem path). Test point:
  the manual browser run.
- Chat page — `/` route, `Home` (inside change). Test point: the manual browser run.

## Acceptance criteria

- [x] Safety Floor: `cd backend && uv run pytest -q` runs before the change; the ticket records the result.
- [x] A client failure in each `QdrantStore` method raises `StoreError` chained to the original.
- [x] Blank question, question over 2,000 characters, 7 Turns, and a Turn field over 4,000 characters each return `422` problem details.
- [x] `LLMError` from `FakeLLM` returns `502` problem details without the exception text.
- [x] `StoreError` from a test-local failing store returns `503` problem details.
- [x] An empty API key returns `503` on `/answers`; `/health` still returns `200`.
- [x] Any other exception returns `500` problem details with no exception text.
- [x] An unknown path returns `404` and a wrong method returns `405`, both as problem details.
- [x] The problem `status` member equals the response status in every case.
- [x] `422` and `502` replies to `Origin: http://localhost:3000` carry `access-control-allow-origin`.
- [x] The page shows `title` and `detail`, keeps the question, offers "Try again", and adds no Turn.
- [x] Manual run: stop Qdrant and see the `503` problem; clear the API key and see the `503` problem; stop the backend and see "Network error".
- [x] `pnpm lint` and `pnpm build` pass.
- [x] Tests call each module only at its agreed test point.
- [x] Old code is deleted: none named by the spec.

## Safety Floor

- `cd backend && uv run pytest -q` before the change: 90 passed, 1 warning.

## Manual run

- Real backend on 8000 behind a scratch CORS launcher for port 3002. Port 3001 was held by the t20 next dev. App code is unchanged.
- No API key in the worktree: the page showed the 503 "The Anthropic API key is not set." problem.
- Dummy key, Qdrant stopped: the page showed the 503 "document store is not reachable" problem.
- Dummy key, Qdrant up: Claude rejected the key and the page showed the 502 problem.
- A 2,001-character question showed the 422 problem.
- Backend stopped: the page showed "Network error".
- Each time the question stayed in the field and "Try again" replaced the failed item. Screenshots: /tmp/claude-1000/s/116630038321/scratchpad/phase3-notes/screens/t21-0{1..6}-*.png

## Blocked by

- #20 — Ticket 2: Follow-up questions and a new Conversation in the browser.
