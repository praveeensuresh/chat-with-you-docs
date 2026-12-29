<!-- Published as GitHub issue #20: https://github.com/praveeensuresh/chat-with-you-docs/issues/20 -->

# Ticket 2: Follow-up questions and a new Conversation in the browser

## Parent

Spec: Web chat with Citation chips (local) — #18.

## What to build

A person asks a follow-up in normal words, such as "what about the second one?", and gets an
Answer that understands it. A "New conversation" button starts again. Follows ADR-0010 and the
Conversation term in `CONTEXT.md`.

- The page keeps the Turns of the Conversation in React state. A Turn is added only after an
  Answer arrives.
- `askForAnswer` sends only the last 6 Turns as `history`, oldest first.
- "New conversation" clears the Conversation. A page reload also clears it.

## Modules

- HTTP front door — `POST /answers` route (no interface change). Test point: `TestClient`
  with `dependency_overrides`.
- Frontend HTTP client — `askForAnswer` (inside change). Test point: the manual browser run.
- Chat page — `/` route, `Home` (inside change). Test point: the manual browser run.

## Acceptance criteria

- [x] Safety Floor: `cd backend && uv run pytest -q` runs before the change; the ticket records the result.
- [x] Route test: with one Turn in `history`, `FakeLLM.calls` holds a rewrite call whose prompt contains that Turn.
- [x] The page sends at most the last 6 Turns.
- [x] A Turn is added only after an Answer, including a refusal.
- [x] "New conversation" empties the page and the Turns; the next question has an empty `history`.
- [x] A reload starts a new Conversation.
- [x] Manual run: a real follow-up gets an Answer that uses the earlier Turn.
- [x] `pnpm lint` and `pnpm build` pass.
- [x] Tests call each module only at its agreed test point.
- [x] Old code is deleted: none named by the spec.

## Manual run

The page ran on port 3001 against the real backend, Qdrant and Claude. The backend ran behind a scratch launcher that adds CORS for 3001. The app code is unchanged.

1. A first question got an Answer with an empty `history`.
2. "Tell me more about the second one." sent one Turn and got an Answer about glob matching, the second method from the first Answer.
3. An off-topic question got the refusal. The next request sent 3 Turns, and the refusal was one of them.
4. "New conversation" emptied the page and moved focus to the question field. The next question sent an empty `history`.
5. With faked replies, 8 Turns gave a `history` of the last 6, oldest first.
6. A reload emptied the page. The next question sent an empty `history`.

The "New conversation" key is disabled while an Answer is pending, so a late Answer cannot land in a new Conversation.

## Safety Floor

Command: `cd backend && uv run pytest -q`. Result before the change: 89 passed, 1 warning.

## Blocked by

- #19 — Ticket 1: Ask a question in the browser, get an Answer.
