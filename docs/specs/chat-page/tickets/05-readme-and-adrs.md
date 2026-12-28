<!-- Published as GitHub issue #23: https://github.com/praveeensuresh/chat-with-you-docs/issues/23 -->

# Ticket 5: README and ADRs for the web chat

## Parent

Spec: Web chat with Citation chips (local) — #18.

## What to build

A visitor to the repo can run the `chat` command and the web page from the README, and a
future reader can find why the HTTP contract and the Conversation look as they do.

- `README.md`: the `chat` command, the `uvicorn` start command for the backend, the
  frontend env file and `pnpm dev`, and a short note on Citation chips.
- ADR: the HTTP contract — `POST /answers`, the status mapping and problem details. Cite
  RFC 9110 §9.3.3, §15.5.21, §15.6.1, §15.6.3, §15.6.4 and RFC 9457 §3, §3.1.2, §3.1.4,
  §4.2.1, §5. Record the `502` reading of §15.6.3 and its fallback.
- ADR: the Conversation kept in the browser, not on the server.
- Update the ADR index and the architecture and dataflow diagrams if they show the CLI as the
  only front door.

## Modules

None. Documentation only.

## Acceptance criteria

- [x] A fresh reader can start Qdrant, the backend and the page from the README alone.
- [x] Two new ADRs exist, follow `docs/adr/template.md`, and are listed in the ADR index.
- [x] Each RFC section cited in the ADR was read from the RFC text.
- [x] Diagrams show the web page and `POST /answers`.
- [x] Old code is deleted: none named by the spec.

## Blocked by

- #22 — Ticket 4: Citation chips with a proof popover.

## Safety Floor

- Command: `cd /home/praveeensuresh/Projects/cwyd-wt/t23/backend && uv run pytest -q`
- Result: 107 passed, 1 warning. Recorded on 2026-12-29 before any change.

## Notes

- The README commands were run. `uv run uvicorn app.main:app --reload` started, `/health` returned `200`, and `POST /answers` with no API key returned a `503` problem with CORS headers. `pnpm dev` served the page after one `.next` cache reset.
- Each RFC quote in ADR-0013 comes from the RFC 9110 and RFC 9457 texts.
- The diagrams were regenerated with archify. Both pass the showcase validation and the browser visual check.
