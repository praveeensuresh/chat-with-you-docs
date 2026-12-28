<!-- Published as GitHub issue #18: https://github.com/praveeensuresh/chat-with-you-docs/issues/18 -->

# Spec: Web chat with Citation chips (local)

Phase 3. The first web page, run on the developer's own machine. Builds on the answer step
(GitHub issue #11) and the ingestion and retrieval pipeline (GitHub issue #2).

Uses the glossary in `CONTEXT.md` (Document, Chunk, Hit, Citation, Grounded answer, Answer,
Turn, Conversation, Rewritten question). Follows ADR-0001 (split backend and frontend, CORS),
ADR-0005 (deep modules and test seams), ADR-0008 (a refusal is a normal result), ADR-0011
(failures stay loud) and ADR-0012 (pnpm for the frontend). Two new ADRs record the decisions of
this phase: the HTTP contract (RFC 9110 and RFC 9457) and the Conversation kept in the browser.

## Problem Statement

A person can ask questions about their Documents only from a terminal. The `chat` command
works, but a hiring manager or a friend will not install Python, start Qdrant and type
commands to try it. The Citations print as plain lines under the text, so the link between a
statement and its proof is hard to see. The backend has no HTTP front door for the Answer, so
no page can reach the answer step at all. The project's promise — answers only from the
Documents, with the proof one glance away — is not yet visible in a browser.

## Solution

A new HTTP front door, `POST /answers`, takes a question and the recent Turns and returns one
Answer as JSON. A new chat page on `localhost:3000` calls it.

- The person types a question. The page shows a "thinking" indicator, then the Answer.
- The Answer text renders as Markdown. Each `[n]` marker becomes a Citation chip inside the
  text: a bracketed blue mono marker on the grounded wash, as `DESIGN.md` sets.
- Hover, keyboard focus or a tap on a chip opens a popover with the Document name, the page and
  the full Chunk text.
- Follow-up questions work: the page keeps the Turns of the Conversation and sends the recent
  ones with each question. The server remembers nothing.
- A "New conversation" button clears the Turns. A page reload also clears them.
- A refusal shows as a normal Answer under the title "Your Documents do not answer this.". A
  failure shows its problem title and detail in ink text with an icon under the question, keeps
  the typed text, and offers "Try again".
- Every error reply from the backend uses RFC 9457 problem details, with a status code chosen
  by RFC 9110.

Both run locally. Browser upload and the live deploy are later phases.

## User Stories

1. As a visitor, I want to type a question into a web page, so that I can try the tool without a terminal.
2. As a visitor, I want to see the Answer in the same page, under my question, so that I can read the Conversation from top to bottom.
3. As a visitor, I want a "thinking" indicator while the Answer is on its way, so that I know the page did not freeze.
4. As a visitor, I want the send control disabled while an Answer is on its way, so that I do not send the same question twice by accident.
5. As a visitor, I want the Answer text to show real bold, lists and paragraphs, so that a long Answer is easy to read.
6. As a visitor, I want each Citation marker shown as a bracketed number chip inside the text, so that I can see which statement each proof belongs to.
7. As a visitor, I want to hover over a chip and see the Document name, the page and the Chunk text, so that I can check the statement without leaving the page.
8. As a visitor on a phone, I want to tap a chip to open and close its popover, so that Citations work without a mouse.
9. As a keyboard user, I want to reach each chip with Tab and open it on focus, so that Citations work without a mouse.
10. As a keyboard user, I want Escape to close an open popover, so that I can dismiss it without moving the focus.
11. As a visitor, I want to move my mouse into an open popover without it closing, so that I can scroll and read a long Chunk.
12. As a screen reader user, I want each chip announced as a Citation with its number, so that I know what the button does.
13. As a visitor, I want the full Chunk text in the popover, in a box that scrolls, so that I see the whole proof and the page stays tidy.
14. As a visitor, I want the same Citation number to mean the same Chunk everywhere in one Answer, so that repeated chips are not confusing.
15. As a visitor, I want a refusal shown as a normal Answer under the title "Your Documents do not answer this." with the sentence "I could not find the answer in your Documents.", so that I understand the Documents do not say.
16. As a visitor, I want to ask a follow-up in normal words, such as "what about the second one?", so that I do not repeat the whole question.
17. As a visitor, I want a "New conversation" button, so that I can change topic without old Turns confusing the next question.
18. As a visitor, I want a page reload to start a new Conversation, so that the page has no hidden state.
19. As a visitor, I want a failed question to show what went wrong, in plain words, under the question, so that I know it was a failure and not a refusal.
20. As a visitor, I want a "Try again" button on a failed question, so that I can send it again without typing it again.
21. As a visitor, I want my typed text kept when a question fails, so that I lose nothing.
22. As a developer, I want a failed question kept out of the Turns, so that the next Rewritten question is not built from a broken history.
23. As a visitor, I want the page in one calm light theme, so that it is comfortable to read.
24. As a visitor, I want the input box fixed at the bottom of the page, so that I can always type the next question.
25. As a developer, I want one HTTP front door, `POST /answers`, that returns one Answer, so that the page and any later client share one contract.
26. As a developer, I want the endpoint to call the existing `answer` front door, so that no answer-step logic is repeated in the HTTP layer.
27. As a developer, I want the request to carry the question and the recent Turns, so that the server stays stateless and survives a restart.
28. As a developer, I want the reply to carry `text`, `found`, `citations`, `input_tokens` and `output_tokens`, so that the page has everything it shows and a later cost display has its numbers.
29. As a developer, I want each Citation in the reply to carry `document_name`, `page` and `text` but not `score`, so that the page gets the proof and no internal number.
30. As a developer, I want a refusal to return `200` with `found: false`, so that a correct outcome is never treated as a failure (ADR-0008).
31. As a developer, I want an empty or blank question rejected with `422`, so that no money is spent on nothing.
32. As a developer, I want a question over 2,000 characters rejected with `422`, so that one request cannot run up the Claude bill.
33. As a developer, I want more than 6 Turns rejected with `422`, so that a request cannot grow without limit.
34. As a developer, I want a Turn field over 4,000 characters rejected with `422`, so that one Turn cannot carry a huge body.
35. As a developer, I want `top_k` fixed on the server, so that a client cannot make one question send many Chunks to Claude.
36. As a developer, I want a Claude failure to return `502`, so that the page can tell "Claude failed" apart from "our code failed".
37. As a developer, I want a missing API key to return `503` on `/answers` only, so that `/health` still works while I fix the key.
38. As a developer, I want a Qdrant outage after startup to return `503`, so that the page shows a temporary outage and not a bug.
39. As a developer, I want an unexpected error to return `500` with no stack trace or exception text, so that internal details do not leak (RFC 9457 §5).
40. As a developer, I want every error reply, including validation errors, unknown paths and wrong methods, to use `application/problem+json`, so that the page has one error handler.
41. As a developer, I want every error reply to carry CORS headers, so that the browser lets the page read the error instead of showing a network failure.
42. As a developer, I want the embedding model loaded once at startup, so that the first question is not slow.
43. As a developer, I want the embedder, store and LLM built once and shared by all requests, so that no request pays a construction cost.
44. As a developer, I want the server to stop at startup with the error when Qdrant is not reachable, so that a broken setup is loud from the first second.
45. As a developer, I want the endpoint tested in memory with the fakes, so that the tests are fast, free and offline.
46. As a developer, I want the Qdrant adapter to raise the project's own `StoreError`, so that the HTTP layer does not need to know the Qdrant client's exception classes.
47. As a developer, I want the backend URL read from `NEXT_PUBLIC_API_URL`, so that the later deploy changes one setting and no code.
48. As a developer, I want the Answer Markdown rendered with raw HTML off, so that text from an untrusted PDF cannot run script in the page.
49. As a developer, I want the CLI and the endpoint to build the real adapters from one place, so that a change to adapter wiring is one edit.
50. As a maintainer, I want `README.md` to explain the `chat` command and how to start the page, so that a visitor can run both.

## Implementation Decisions

### Decisions this phase rests on

- **One answer path.** The endpoint calls `answer` unchanged. No prompt, marker, refusal or rewrite logic lives in the HTTP layer (spec #11, ADR-0007).
- **Refusal is a result.** `found: false` returns `200` (ADR-0008).
- **Failures stay loud.** `LLMError` is never turned into a refusal (ADR-0011).
- **Split apps and CORS.** The page calls the backend directly across origins (ADR-0001). The allowed origin stays `http://localhost:3000` for this phase.

### HTTP contract (new ADR)

- **Method and path.** `POST /answers`. RFC 9110 §9.3.3: POST asks the target resource to process the enclosed representation. Nothing is stored, so success is `200`, not `201`. A GET body has no defined semantics (RFC 9110 §9.3.1), so GET is not used.
- **Request body** (`application/json`): `question` (string) and `history` (array of `{question, answer}` objects, oldest first). No `top_k` field; the server uses the existing default.
- **Request limits.** `question`: 1 to 2,000 characters after leading and trailing whitespace is removed. `history`: at most 6 Turns. Each Turn `question` and `answer`: at most 4,000 characters. A breach returns `422` (RFC 9110 §15.5.21).
- **Reply body** (`200`, `application/json`): `text`, `found`, `citations` (array of `{document_name, page, text}` in Citation order), `input_tokens`, `output_tokens`. Field names are snake_case, the same as the `Answer` and `Hit` fields.
- **Status codes** (RFC 9110 §15):
  - `200` — an Answer, including a refusal.
  - `422` — the request body breaks the schema or the limits.
  - `502` — `LLMError` from the Claude call (§15.6.3; the backend acts as a gateway to Claude for this call).
  - `503` — the API key is missing, or `StoreError` from the store (§15.6.4).
  - `500` — any other exception (§15.6.1).
- **Error body.** Every error reply uses `application/problem+json` (RFC 9457 §3), including FastAPI's request validation errors and Starlette's `404` and `405`. Members: `type`, `title`, `status`, `detail`.
  - `type` is `about:blank` for every problem in this phase. RFC 9457 §4.2.1: the problem has no meaning beyond its status code, and `title` is the status phrase ("Bad Gateway", "Service Unavailable").
  - `status` equals the real response status (RFC 9457 §3.1.2).
  - `detail` tells the person what to do, not how the code failed (RFC 9457 §3.1.4). It never carries exception text or a stack trace (RFC 9457 §5). The `422` detail names the field and the limit.
  - No `instance` member.
- **CORS on errors.** Errors from `answer` are turned into problem replies inside the route, so the CORS layer still adds its headers. Starlette's outermost error layer sits outside the CORS layer, and a reply built there reaches the page without CORS headers.

### Startup and wiring

- A FastAPI lifespan hook builds the embedder, store and LLM once. It warms the embedding model with one throw-away query embed, so the first real question does not load the model.
- `ClaudeLLM` is built only when `anthropic_api_key` is set. When it is empty, the server still starts, `/health` works, and `/answers` returns `503` with a detail that says the API key is not set.
- The store is built at startup as today. If Qdrant is not reachable, `QdrantStore` construction fails and the server stops with the error. A Qdrant outage after startup reaches `/answers` as `StoreError` and returns `503`.
- The route receives the three adapters through FastAPI dependencies. Tests replace them with `FakeEmbedder`, `FakeVectorStore` and `FakeLLM` through `dependency_overrides`.
- The three adapter factories move out of the command line module into one shared wiring module. The command line imports them by name, so the existing CLI tests that patch them in the command line module still work.

### Store errors

- A new `StoreError` sits beside `LLMError` in the seams module. `QdrantStore` turns any Qdrant client failure in `upsert`, `delete_by_document`, `search` and `clear` into `StoreError`, chained to the original. Construction is not wrapped; the startup failure stays as it is.

### The page

- One route, `/`, in the Next.js app. It replaces the starter page.
- The Conversation lives in React state: a list of Turns that have an Answer, plus the shown items (question, Answer or problem). Only answered Turns go into `history`, and only the last 6 are sent.
- The send control is disabled while a request is in flight. A "thinking" indicator shows in place of the Answer.
- On a problem reply, the page shows `title` and `detail` in ink text with an icon under the question (not the `--color-error` token, which breaks the `DESIGN.md` colour rules), keeps the question text, and offers "Try again". A network failure with no reply shows a fixed problem with the title "Network error". No Turn is added.
- "New conversation" clears the Conversation. A reload clears it too.
- The Answer text is rendered as Markdown with `react-markdown`, a new frontend dependency. Raw HTML stays off (its default). Each valid `[n]` marker is replaced by a Citation chip before rendering, through the renderer's link override.
- A Citation chip is a real `button`. Hover and keyboard focus open its popover; a click or tap toggles it; Escape closes it. The pointer can move into the popover without closing it, and no timer closes it (WCAG 2.2 success criterion 1.4.13). The accessible name says "Citation n".
- The popover shows the Document name, the page and the full Chunk text, in a box with a maximum height that scrolls. There is no "View source" link, because the PDF file is not kept.
- The page uses the light theme only (DESIGN.md defines no dark palette). Layout: one column, Citation chips, input fixed at the bottom. The visual design is made with the `impeccable` skill in the page ticket.
- Where `DESIGN.md` and this spec differ, `DESIGN.md` sets the look and this spec sets the behaviour and the scope. The user decided this on 2026-12-29: light theme only; Citation chips look like bracketed blue mono markers on the grounded wash; errors use ink text with an icon; a refusal shows the title "Your Documents do not answer this." above the backend's own refusal sentence, which does not change.
- The backend URL comes from `NEXT_PUBLIC_API_URL` (already in the frontend env example).

### Documentation

- `README.md` gains the `chat` command, the `uvicorn` start command, and the steps to start the page.
- Two ADRs: the HTTP contract (RFC 9110, RFC 9457), and the Conversation kept in the browser.

### Dependencies

- Backend: nothing new. FastAPI's test client needs `httpx`, which `qdrant-client` already installs.
- Frontend: `react-markdown`.

## Module Design

### HTTP front door — `POST /answers` route (interface change)

1. **Name and job.** The `POST /answers` route turns one JSON request (question and recent Turns) into one JSON Answer or one RFC 9457 problem reply.
2. **What it hides.** Request parsing and the four limits; whitespace trimming of the question; building `Turn` values; reading the three adapters from the lifespan state; the missing-key check; the call to `answer` with the server's `top_k`; turning `Answer` and its `Hit` list into the reply shape without `score`; mapping `LLMError` to `502`, `StoreError` and the missing key to `503`, and any other exception to `500`; building every problem body; the problem handlers for validation errors, `404` and `405`; the lifespan hook that builds the adapters and warms the model.
3. **Interface.**
   - Input: `POST /answers`, `Content-Type: application/json`, body `{"question": str, "history": [{"question": str, "answer": str}]}`. Limits: question 1–2,000 characters after trimming; at most 6 Turns; each Turn field at most 4,000 characters.
   - Output: `200`, `application/json`, `{"text": str, "found": bool, "citations": [{"document_name": str, "page": int, "text": str}], "input_tokens": int, "output_tokens": int}`.
   - Errors: `application/problem+json` with `type: "about:blank"`, `title` (status phrase), `status`, `detail`. `422` schema or limit breach; `502` `LLMError`; `503` missing API key or `StoreError`; `500` any other exception. Every reply, error or not, carries CORS headers for `http://localhost:3000`.
   - Order: none. Each request is independent. The client owns the Turns.
   - Configuration: `anthropic_api_key` (missing → `503`), plus the existing Qdrant and embedding settings, which must be valid at startup.
   - Performance: the embedding model is loaded before the first request is served.
4. **Test point.** The FastAPI app through `TestClient`, with the three adapter dependencies replaced by `FakeEmbedder`, `FakeVectorStore` and `FakeLLM` through `dependency_overrides`.
5. **Deletion test.** Delete the route and the page has no way to reach `answer`. Its work — limits, Turn building, reply shaping, status mapping, problem bodies — reappears in a Next.js proxy route or in the page itself, which cannot import Python. It earns its keep.
6. **Second design.** Shared: no — 1 caller (the chat page); counted by search, the page does not exist yet. Outside system: no — it reaches Claude and Qdrant only through the existing seams. Short note: a session design (`POST /conversations` returning an ID, then `POST /conversations/{id}/answers`, with the Turns held on the server) was considered. It lost because Hugging Face Spaces restarts and sleeps, which would lose every Conversation, and `answer` already takes the history as an input.
7. **Current tests.** none for this route. `/health` has no test either.
8. **Old code to delete.** none.

### Store seam — `VectorStore` errors, `QdrantStore`, new `StoreError` (interface change)

1. **Name and job.** `QdrantStore` stores and searches Chunks in Qdrant, and now reports every Qdrant failure as the project's own `StoreError`.
2. **What it hides.** The Qdrant client's exception classes (`UnexpectedResponse`, `ResponseHandlingException` and the transport errors under them). Callers catch one project type, as they already do with `LLMError`.
3. **Interface.**
   - Methods unchanged: `upsert(chunks)`, `delete_by_document(document_id)`, `search(query_vector, top_k)`, `clear()`.
   - Errors: each method raises `StoreError`, chained to the original exception, when the Qdrant client fails. Construction is unchanged and still raises the client's own exception when Qdrant is not reachable.
   - `StoreError` is a plain `Exception` subclass in the seams module, beside `LLMError`.
   - Order: unchanged — build once, then call methods in any order.
   - `FakeVectorStore` is unchanged. Tests that need a failing store use a test-local stand-in whose `search` raises `StoreError`.
4. **Test point.** `QdrantStore` at its own interface with the Qdrant client patched, as the existing adapter tests do.
5. **Deletion test.** Delete `StoreError` and the route must import the Qdrant client's exception classes to choose `503` over `500`. The vendor types cross the seam into the HTTP layer, and a change of vector database changes the route.
6. **Second design.** Shared: yes — the `VectorStore` interface has 3 production callers (`ingest`, `search`, the `reset` command) and 2 adapters (`QdrantStore`, `FakeVectorStore`); counted with `trail grep`. Outside system: yes — Qdrant. Design It Twice:
   - **Chosen: `QdrantStore` raises `StoreError` from every method.** One project error type per outside system, the same shape as `LLMError` (ADR-0011). Smallest interface change; vendor types stay behind the seam.
   - **Rejected: the route catches the Qdrant client's exception classes.** No seam change, but vendor types leak into the HTTP layer, and the route breaks when the client library renames a class.
   - **Rejected: the route maps every non-`LLMError` exception to `503`.** No new type, but a bug in our code shows as "try again later". That hides bugs, against the `500` decision and ADR-0011.
   - **Rejected: a health probe to Qdrant before each `search`.** It adds a network round-trip to every question and still races: Qdrant can fail between the probe and the search.
   - **Rejected: lazy construction, so a Qdrant outage at startup also gives `503`.** The server would start in a broken state and the first visitor would find out. A loud stop at startup is clearer for a local phase, and it keeps construction unchanged.
7. **Current tests.** `backend/tests/test_adapters.py`: the `test_qdrant_store_*` tests (11 tests) cover construction, upsert, search, delete and clear.
8. **Old code to delete.** none.

### Adapter wiring — shared factories (inside change)

1. **Current tests.** `backend/tests/test_cli.py` patches the three factories in the command line module for every command. These tests must pass unchanged after the move.
2. **Old code to delete.** The three factory definitions in the command line module. They move to the shared wiring module; the command line keeps only the imports.
3. **Second design.** Shared: yes — the factories have 2 callers (`cli.py`, `main.py`). Outside system: no. Design It Twice:
   - **Chosen: a shared `app.wiring` module.** One home for adapter building, so a wiring change is one edit (story 49).
   - **Rejected: the route imports the command line's private factories.** It couples the HTTP layer to the command line.
   - **Rejected: `main.py` keeps its own copy.** Adapter building would have two homes that can drift apart.

### Command line — `cli` (inside change)

1. **Current tests.** `backend/tests/test_cli.py` (ingest, search, reset and chat through `CliRunner`).
2. **Old code to delete.** none beyond the factory move above.

### Answer core — `answer` (no change)

`answer` is used as it is. It is listed because the route depends on it. Current tests: `backend/tests/test_answer.py`.

### Frontend HTTP client — `askForAnswer` (new interface)

1. **Name and job.** `askForAnswer` sends one question and the recent Turns to `POST /answers` and returns the Answer or a problem.
2. **What it hides.** Reading `NEXT_PUBLIC_API_URL`; the JSON request and reply shapes; telling a `200` Answer from an `application/problem+json` reply; turning a network failure (no reply) into a problem with the title "Network error"; keeping only the last 6 Turns.
3. **Interface.**
   - Input: `question: string`, `turns: Turn[]` where `Turn = {question: string, answer: string}`.
   - Output: a promise of `{ok: true, answer: Answer}` or `{ok: false, problem: Problem}`. `Answer` mirrors the reply body. `Problem = {title: string, status: number, detail?: string}`.
   - Errors: never throws for HTTP or network failures; they come back as `ok: false`.
   - Order: none.
4. **Test point.** The manual browser run (ticket decision: no frontend test tool in this phase). `pnpm lint` and `pnpm build` type-check it.
5. **Deletion test.** Delete it and the page repeats the fetch, the URL, the shape checks and the network-failure handling at the send and the "Try again" paths.
6. **Second design.** Shared: no — 1 caller (the page), with 2 call paths (send and "Try again"). Outside system: no — our own backend. Short note: throwing on problems was considered. It lost because the page must show every problem the same way, and a result value makes that path impossible to forget.
7. **Current tests.** none — new module.
8. **Old code to delete.** none.

### Answer renderer — `AnswerText` (new interface)

1. **Name and job.** `AnswerText` renders the Answer text as Markdown with each valid `[n]` marker shown as a Citation chip.
2. **What it hides.** The `react-markdown` set-up with raw HTML off; finding the `[n]` markers; mapping marker n to Citation n; the link override that renders a chip in place of a marker.
3. **Interface.**
   - Input: `text: string`, `citations: Citation[]` where `Citation = {document_name: string, page: number, text: string}`.
   - Output: rendered React content.
   - Errors: a marker with no matching Citation renders as plain text. The backend already drops such markers (spec #11), so this is a guard only.
4. **Test point.** The manual browser run, with a real Answer that has repeated and multiple markers. `pnpm lint` and `pnpm build` type-check it.
5. **Deletion test.** Delete it and the page holds the Markdown set-up and the marker parsing next to the Conversation state, mixing two jobs in one file.
6. **Second design.** Shared: no — 1 caller (the page). Outside system: no. Short note: a remark plugin that walks the Markdown tree was considered. It lost because the link override is smaller and needs no tree code.
7. **Current tests.** none — new module.
8. **Old code to delete.** none.

### Citation chip — `CitationChip` (new interface)

1. **Name and job.** `CitationChip` shows a Citation number as a button and opens a popover with that Citation's proof.
2. **What it hides.** Open and close state; hover, focus, tap and Escape handling; keeping the popover open while the pointer is inside it; placement next to the chip; the scrollable proof box; the accessible name.
3. **Interface.**
   - Input: `number: number`, `citation: Citation`.
   - Output: a button and its popover.
   - Behavior: hover or focus opens; click or tap toggles; Escape closes and keeps focus on the chip; pointer inside the popover keeps it open; no timer closes it (WCAG 2.2 SC 1.4.13).
4. **Test point.** The manual browser run with a mouse, with the keyboard only, and at a phone width.
5. **Deletion test.** Delete it and `AnswerText` holds the popover state and the event handling for every chip.
6. **Second design.** Shared: no — 1 caller (`AnswerText`). Outside system: no. Short note: a click-only chip was considered. It lost because the NotebookLM feel needs hover, and WCAG 1.4.13 is met with hover plus focus plus tap.
7. **Current tests.** none — new module.
8. **Old code to delete.** none.

### Chat page — `/` route, `Home` (interface change)

1. **Name and job.** The `/` page holds one Conversation: it takes questions, shows Answers and problems, and keeps the Turns.
2. **What it hides.** The Conversation state; the in-flight flag and the "thinking" indicator; adding a Turn only after an Answer; "Try again" with the kept question; "New conversation"; the fixed input box; the light theme.
3. **Interface.** A browser route at `/` with no query parameters. It needs `NEXT_PUBLIC_API_URL` at build time.
4. **Test point.** The manual browser run against the real backend, with a real Document and the real Claude.
5. **Deletion test.** Delete it and there is no web chat; the project is CLI only again.
6. **Second design.** Shared: no — a page has no code callers. Outside system: no. Short note: keeping the Conversation in `sessionStorage` was considered. It lost because a reload that clears the chat is normal for a demo and needs no code.
7. **Current tests.** none. The page is the Next.js starter page.
8. **Old code to delete.** The starter page content, and the starter images in `public/` that only it uses, in the page ticket.

## Testing Decisions

A good test checks what a caller observes at the module's interface. For the route that is
the status code, the content type and the JSON body, plus what the fakes recorded. Tests must
not call `answer` internals, must not patch the route's helpers, and must not reach into the
Anthropic or Qdrant clients from route tests.

The Safety Floor holds before work starts: the existing suite (85 tests) runs and passes. It
covers `answer`, `search`, the adapters and the CLI. The factory move is a refactor of the
CLI; the existing CLI tests already pin its behavior, so they act as the characterization
tests. No new characterization test is needed.

Test points:

- The `POST /answers` route — `TestClient` with `dependency_overrides` giving the fakes.
- `QdrantStore` errors — at its own interface with the Qdrant client patched.
- The CLI — the existing `CliRunner` tests, unchanged.
- The frontend modules — one manual browser run, plus `pnpm lint` and `pnpm build` passing.

Prior art: the CLI tests (factories patched, asserts on output and exit code), the adapter
tests (client patched, asserts on what is raised), and the answer tests (fakes injected,
asserts on returned values and on `FakeLLM.calls`).

Route test cases:

- A matching question returns `200` with `text`, `found: true`, `citations` with `document_name`, `page` and `text`, and both token counts. No Citation has `score`.
- A question with no matching Chunks returns `200` with `found: false` and the refusal sentence.
- `history` reaches `answer`: with one Turn, `FakeLLM.calls` has a rewrite call whose prompt holds that Turn.
- The server's default `top_k` is used; a `top_k` field in the body has no effect.
- Blank question, question over 2,000 characters, 7 Turns, and a Turn field over 4,000 characters each return `422` as `application/problem+json` with `type`, `title`, `status` and `detail`.
- `LLMError` from `FakeLLM` returns `502` problem details, and the detail does not contain the exception text.
- `StoreError` from a failing store returns `503` problem details.
- An empty API key returns `503` problem details on `/answers`, and `/health` still returns `200`.
- Any other exception returns `500` problem details with no exception text.
- An unknown path returns `404` and a wrong method returns `405`, both as problem details.
- A request with `Origin: http://localhost:3000` gets `access-control-allow-origin` on a `200`, a `422` and a `502` reply.
- The problem `status` member equals the response status in every error case.

`QdrantStore` test cases: a client failure in each of `upsert`, `delete_by_document`,
`search` and `clear` raises `StoreError` chained to the original.

Manual run (part of the page ticket and the Citation ticket): ingest a real PDF, start the
backend and the page, ask a question with Citations, a follow-up, and a question the PDF
cannot answer; open a chip with the mouse, with Tab, and at a phone width; stop Qdrant and see
the `503` problem; clear the API key and see the `503` problem.

## Out of Scope

- Browser upload of Documents. A later phase; it will also keep the PDF so that a "View source" link can open it.
- The live deploy to Hugging Face Spaces and Vercel, and the production CORS origin.
- Streaming the Answer token by token, although `DESIGN.md` describes it.
- A list of source quotes under each Answer, although `DESIGN.md` describes it. The popover is the only proof view.
- Keeping a Conversation across a reload, or storing Conversations on the server.
- A client-set `top_k`.
- Showing the Rewritten question.
- A cost display in the page (the token counts arrive, but the page does not show them).
- Frontend test tools (Vitest, Playwright).
- Problem type URIs other than `about:blank`.
- Retries, rate limits and a spend cap.
- The eval script.
- Auth and multi-user work.

## Further Notes

- Suggested ticket order: (1) the endpoint happy path with the lifespan, the dependencies and the factory move, proven with `curl`; (2) the honest edges — limits, problem details, `502`, `503`, `500`, `StoreError`, CORS on errors; (3) the chat page with the `impeccable` skill — Conversation, thinking indicator, problems, "Try again", "New conversation"; (4) Markdown and Citation chips with the popover; (5) `README.md` and the two ADRs.
- The `500` path matters for CORS. A reply built by Starlette's outermost error layer has no CORS headers, so the browser hides it as a network failure. The route turns errors into problem replies itself.
- RFC 9110 §15.6.3 describes `502` for a server "acting as a gateway or proxy". The backend acts as a gateway to Claude for this call. If a reviewer reads it more strictly, `500` is the fallback; the ADR records the choice.
- WCAG 2.2 is a W3C standard, not an RFC.
