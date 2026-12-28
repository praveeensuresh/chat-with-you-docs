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

- [ ] Safety Floor: `cd backend && uv run pytest -q` runs before the change; the ticket records the result.
- [ ] Route test: with one Turn in `history`, `FakeLLM.calls` holds a rewrite call whose prompt contains that Turn.
- [ ] The page sends at most the last 6 Turns.
- [ ] A Turn is added only after an Answer, including a refusal.
- [ ] "New conversation" empties the page and the Turns; the next question has an empty `history`.
- [ ] A reload starts a new Conversation.
- [ ] Manual run: a real follow-up gets an Answer that uses the earlier Turn.
- [ ] `pnpm lint` and `pnpm build` pass.
- [ ] Tests call each module only at its agreed test point.
- [ ] Old code is deleted: none named by the spec.

## Blocked by

- #19 — Ticket 1: Ask a question in the browser, get an Answer.
