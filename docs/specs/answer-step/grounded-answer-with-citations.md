<!-- Published as GitHub issue #11: https://github.com/praveeensuresh/chat-with-you-docs/issues/11 -->

# Spec: Grounded answer with Citations (CLI chat)

Phase 2. Backend only, proven from the command line. Builds on the ingestion and retrieval
pipeline (GitHub issue #2). Replaces the earlier Phase 2 spec (GitHub issue #6).

Uses the glossary in `CONTEXT.md` (Document, Chunk, Hit, Citation, Grounded answer, Answer,
Turn, Rewritten question). Follows ADR-0004 (pipeline), ADR-0005 (deep modules and test
seams), and ADR-0007 to ADR-0011 (the decisions for this phase), unchanged except for the
dated amendment to ADR-0011's default model.

## Problem Statement

A person can load a Document and find the Chunks that match a question, but the command line
only prints raw Chunks. The person has to read the pieces and work out the answer alone.
There is no Answer, no wording, and no way to tell "the Documents do not say" apart from
"nothing matched the words you used". A follow-up such as "what about the second one?"
finds nothing useful, because the search sees those words on their own. The project's
headline promise — answer only from the Documents, and show the proof — is not yet kept.

## Solution

A new front door, `answer`, turns a question into an Answer: text written only from the
Chunks that were found, the Citations it used, a plain `found` signal that says whether the
Documents held the answer at all, and the tokens the turn cost.

- The Hits found for the question are numbered and given to Claude with their Document name
  and page.
- Claude writes the answer and marks each statement with the number of the Chunk it came
  from. Those markers become the Citations, built on our side, so a page can never be
  invented.
- When the Chunks do not hold the answer, Claude replies with a fixed marker. The Answer
  comes back with `found` false and a friendly sentence.
- When recent Turns exist, the question is first turned into a Rewritten question, and the
  search runs on that.
- A `chat` command keeps a session open, holds the Turns, and prints each Answer with its
  Citations and token counts.

The real work sits behind the one front door. The `chat` command is a thin wrapper, so the
later web page and the eval script reuse `answer` with no new logic.

## User Stories

1. As a developer, I want to ask a question from the command line and get an Answer in plain
   words, so that I can see the whole pipeline work end to end.
2. As a developer, I want the Answer built only from the Chunks that were found, so that the
   tool cannot invent facts.
3. As a developer, I want the Answer to carry the Citations it used, so that I can check
   every statement against the Document.
4. As a developer, I want each Citation to name the Document and the page, so that I can open
   the source and read it myself.
5. As a developer, I want each Citation to carry the Chunk text, so that I can judge the
   Answer without opening the Document.
6. As a developer, I want Claude to mark its statements with Chunk numbers, so that the
   Citations are the Chunks it really used, not every Hit that was searched.
7. As a developer, I want a marker that points at a Chunk that was never sent to be dropped,
   so that an invented Citation never reaches the person.
8. As a developer, I want the markers left in the text to be renumbered to match the order of
   the Citation list, so that "[2]" in the text always means the second Citation printed.
9. As a developer, I want the same Chunk marked twice to appear once in the Citation list, so
   that the proof is not padded with repeats.
10. As a developer, I want an Answer with no markers to still come back, with an empty
    Citation list and `found` true, so that the eval script can later score "answered
    without proof" as its own kind of failure.
11. As a developer, I want the tool to say it cannot find the answer when the Chunks do not
    hold it, so that the Grounded answer promise is kept.
12. As a developer, I want a refusal to be a normal result and not an error, so that callers
    do not treat a correct outcome as a breakage.
13. As a developer, I want a plain `found` signal on the Answer, so that a refusal is told
    apart from an Answer that cited nothing.
14. As a developer, I want the refusal marker replaced with friendly wording before it is
    shown, so that a person never sees machinery in the text.
15. As a developer, I want a question with zero Hits to return "not found" without the answer
    call to Claude, so that no money is spent on an outcome that is already known.
16. As a developer, I want each Chunk in the prompt to show its Document name and page, so
    that Claude can answer questions about where something came from.
17. As a developer, I want five Chunks used by default, with the number changeable, so that
    the eval script can later tune it with evidence.
18. As a developer, I want a `chat` command that keeps a session open, so that I can ask
    several questions without starting again.
19. As a person using `chat`, I want to ask a follow-up question in normal words, so that I do
    not have to repeat the whole question every time.
20. As a developer, I want a follow-up turned into a Rewritten question before the search
    runs, so that the search is never given words that mean nothing on their own.
21. As a developer, I want the rewrite skipped when there is no history, so that the first
    question of a session does not pay for a Claude call that does nothing.
22. As a developer, I want only the last 6 Turns read, so that a long conversation does not
    grow the prompt without limit.
23. As a developer, I want a Turn to hold only the question and the answer text, so that the
    rewrite prompt stays small and free of noise.
24. As a developer, I want each printed Citation trimmed to about 200 characters, so that the
    screen stays readable while still showing the proof.
25. As a developer, I want the tokens used by each turn printed, so that I learn what the
    system really costs.
26. As a developer, I want the token counts to include the rewrite call as well as the answer
    call, so that the printed cost is the full cost of the turn.
27. As a developer, I want a ceiling on reply length, so that one reply cannot run away with
    my money.
28. As a developer, I want a failed Claude call to fail loudly, so that a bad API key is never
    disguised as "your Documents do not say".
29. As a developer, I want a failed Claude call to raise the project's own error type, so that
    no caller has to know Anthropic's exception classes.
30. As a developer, I want the `chat` session to stay open after an error, so that one bad
    call does not end my work.
31. As a developer, I want `chat` to stop at start with a clear message when the API key is
    missing, so that I do not type a question only to see it fail.
32. As a developer, I want `chat` to end on `exit` or end of input, so that I can leave the
    session cleanly.
33. As a developer, I want the model set in one place, so that changing it is one edit.
34. As a developer, I want to swap in a fake Claude during tests, so that tests run fast,
    free, and offline.
35. As a developer, I want to script the fake's replies, so that I can test a refusal, a bad
    marker, and a missing marker on demand — cases the real Claude cannot be made to produce
    reliably.
36. As a developer, I want to see the prompts the fake was given, so that I can prove the
    Chunks were numbered and the history was passed, without calling Claude.
37. As a maintainer, I want the answer path behind one front door, so that the web page and
    the eval script reuse it with no new logic.
38. As a maintainer, I want no LangGraph or Anthropic type to leave the front door, so that no
    caller gains a dependency on either.
39. As a maintainer, I want a passing test suite over the answer path, so that later changes
    are safe.

## Implementation Decisions

### Decisions this phase rests on

Each rule has one home — the ADR named beside it. This spec states which decisions apply, so
that tuning a rule changes one file.

- The answer path is a LangGraph graph held inside the `answer` front door. Nothing outside
  knows the graph exists — ADR-0007.
- Grounding is enforced by the prompt rule with the fixed marker `NOT_IN_DOCUMENTS`. There is
  no score cut-off. Zero Hits return the refusal without the answer call — ADR-0008.
- Citations come from numbered markers mapped back to the Hits that were sent. A Citation is
  an existing Hit, not a new type — ADR-0009.
- Follow-ups are handled by a rewrite step that runs only when history exists, and reads only
  the last 6 Turns — ADR-0010.
- One model for every call, failures raise, a reply ceiling, and per-turn token counts on the
  Answer. The new seam, its adapter and its fake live beside the existing ones — ADR-0011.

### Decisions made in this spec

- **Marker format.** A marker is a Chunk number in square brackets, for example `[2]`.
  Numbers start at 1 and follow the order of the Hits sent.
- **Citation order.** Citations are listed in the order their marker first appears in the
  text. A repeated marker gives one Citation.
- **Renumbering.** Valid markers in the returned text are renumbered to the Citation list's
  positions. Invalid markers are removed from the text.
- **Refusal detection.** A reply that contains `NOT_IN_DOCUMENTS` is a refusal: `found` is
  false, Citations are empty, and the text is replaced with "I could not find the answer in
  your Documents."
- **Token counts.** The Answer carries input and output tokens summed over every Claude call
  in the turn: the rewrite call when it runs, and the answer call when it runs.
- **Zero Hits with history.** The rewrite still runs, because the search needs the Rewritten
  question. Only the answer call is skipped. The rewrite's tokens are still counted.
- **Question for the answer call.** When history exists, the answer call gets the Rewritten
  question, not the raw follow-up. The Chunks were found for the Rewritten question.
- **The ceiling** `answer_max_tokens` applies to every call through the Claude adapter. The
  rewrite reply is short, so it never reaches it.
- **Grounding rule placement.** The grounding rule and marker instructions go in the system
  prompt. The numbered Chunks and the question go in the user prompt.
- **Errors.** The Claude adapter raises `LLMError`, chained to the original Anthropic error.
  `answer` does not catch it.

### Command line

`chat` opens a session. It checks that `anthropic_api_key` is set and exits with code 1 and a
message when it is not. Then, for each line read: call `answer`, print the text, print each
Citation as its number, Document name, page and the Chunk text trimmed to about 200
characters, print the tokens used for that turn, and append the Turn. The loop keeps every
Turn; `answer` reads only the last 6. On `LLMError` or any other error it prints the message
to standard error and reads the next line. It ends on `exit` or end of input.

### Configuration

Two new settings: `answer_model` (default `claude-sonnet-5-5`, ADR-0011 as amended) and
`answer_max_tokens` (default 1024). The existing `anthropic_api_key` becomes required for the
`chat` command only. `ingest`, `search` and `reset` still run without it.

### Dependencies

Nothing new to install. `anthropic` and `langgraph` are already declared. `langgraph` is used
for the graph only. The Claude call goes through the LLM seam and the `anthropic` client
directly, never through a LangChain model wrapper (ADR-0011).

## Module Design

### Answer core — `answer` (new interface)

1. **Name and job.** `answer` turns a question and recent Turns into an Answer grounded in
   the stored Chunks.
2. **What it hides.** The rewrite decision and the rewrite call; the search call; the
   zero-Hit short cut; prompt building with numbered Chunks; the answer call; refusal
   detection; marker parsing, de-duplication, dropping and renumbering; Citation building;
   token summing; the 6-Turn window; the LangGraph graph and its two conditional edges
   (history present → rewrite; zero Hits → refuse).
3. **Interface.**
   - Input: `question: str`, `history: list[Turn]`, `embedder: Embedder`,
     `store: VectorStore`, `llm: LLM`, `top_k: int = 5`.
   - Output: `Answer` — `text: str`, `citations: list[Hit]`, `found: bool`,
     `input_tokens: int`, `output_tokens: int`.
   - `Turn` — `question: str`, `answer: str`.
   - Errors: `LLMError` from the `llm` passes through unchanged. Embedder and store errors
     pass through unchanged, as in `search`.
   - Order: none. Each call is independent. The caller owns the Turn list and appends to it.
   - `Answer` and `Turn` are plain dataclasses. No LangGraph state or Anthropic type is
     returned. The embedder and store are pass-through arguments handed to `search`, not
     bundled behind one slot, because a bundle would be a seam with a single adapter
     (ADR-0005).
4. **Test point.** `answer` itself, with `FakeEmbedder`, `FakeVectorStore` and `FakeLLM`
   injected — the same seam level at which `ingest` and `search` are tested.
5. **Deletion test.** Delete `answer` and its work reappears in every caller: the `chat`
   command now, the web endpoint and the eval script later, each repeating rewrite, prompt
   building, marker parsing and refusal handling. It earns its keep.
6. **Second design.** Shared: no — 1 production caller today (the `chat` command), with the
   web endpoint and eval script planned. Outside system: no — it reaches Claude only through
   the LLM seam. Short note: a session object (`Chat(llm, ...)` holding the Turns with an
   `ask(question)` method) was considered. It lost because it hides state the web layer must
   own per request, and a stateless function with history passed in fits both the CLI loop
   and an HTTP request.
7. **Current tests.** none — new module.
8. **Old code to delete.** none.

### LLM seam — `LLM`, `ClaudeLLM`, `FakeLLM` (new interface)

1. **Name and job.** The `LLM` seam takes a system prompt and a user prompt and returns the
   reply text with its token counts.
2. **What it hides.** In `ClaudeLLM`: building the Anthropic client from the API key,
   sending the configured model and the `answer_max_tokens` ceiling, joining the reply's text
   blocks, reading input and output token counts, and turning any Anthropic exception into
   `LLMError`. In `FakeLLM`: returning scripted replies in order and recording every prompt
   pair it received.
3. **Interface.**
   - `complete(system: str, prompt: str) -> LLMReply`.
   - `LLMReply` — `text: str`, `input_tokens: int`, `output_tokens: int`.
   - Errors: `LLMError` on any failure (auth, network, rate limit, bad model ID). No retries.
   - Order: none. `ClaudeLLM` is built once with `api_key`, `model` and `max_tokens`.
   - `FakeLLM(replies: list[str | Exception])` exposes the recorded prompts as `calls`. It
     raises a scripted exception in place of a reply. It raises when its script runs out, so
     a test that triggers an extra call fails loudly.
4. **Test point.** `FakeLLM` is exercised through `answer`. `ClaudeLLM` is tested at its own
   interface with the Anthropic client patched, as the existing adapter tests patch the
   Qdrant client.
5. **Deletion test.** Delete the seam and `answer` must build the Anthropic client itself.
   Tests can then no longer script a refusal, a bad marker or a missing marker, and every
   test calls the network. The work reappears inside `answer` and in every test.
6. **Second design.** Shared: yes — 2 callers inside `answer` (the rewrite step and the
   answer step) and 2 adapters (`ClaudeLLM`, `FakeLLM`), which makes the seam real. Outside
   system: yes — the Anthropic Messages API. Design It Twice:
   - **Chosen: `complete(system, prompt) -> LLMReply`.** Two strings in, text and counts
     out. Prompt building stays in `answer`, where the fake can observe it. The grounding
     rule sits in the system prompt, apart from the Chunk text.
   - **Rejected: `complete(prompt) -> LLMReply`.** One string. Smaller, but the grounding
     rule and the untrusted Chunk text share one channel, which weakens the instruction.
   - **Rejected: `complete(messages: list[dict], **params)`** mirroring the Messages API.
     It leaks the vendor's message shape into `answer`, and the fake has to model it.
   - **Rejected: task methods `rewrite(question, turns)` and `answer(question, hits)`.**
     Prompt building moves into the adapter, so the fake cannot prove the Chunks were
     numbered, and every adapter repeats the prompts.
   - **Rejected: a LangChain chat model wrapper.** Vendor and framework types pass the
     slot (ADR-0011).
7. **Current tests.** none — new seam. The existing fake and adapter tests are the prior
   art.
8. **Old code to delete.** none.

### Command line — `chat` command (interface change)

1. **Name and job.** `chat` runs an interactive session that sends each line to `answer`
   and prints the result.
2. **What it hides.** Building the real embedder, store and `ClaudeLLM` from settings; the
   API-key check; holding the Turns; formatting Citations and token counts; keeping the
   loop alive after an error.
3. **Interface.** `chat [--top-k N]` (default 5). Reads lines from standard input and skips
   empty lines. Exits with code 0 on `exit` or end of input, and with code 1 when
   `anthropic_api_key` is empty. Exits with code 1 when an adapter cannot be built at
   startup, with the error on standard error. Errors during a turn go to standard error and
   the loop continues.
4. **Test point.** The Typer app through `CliRunner`, with the factory functions patched to
   return fakes — the same test point the existing CLI tests use.
5. **Deletion test.** Delete `chat` and a person has no way to reach `answer` until the web
   page exists. The wiring of real adapters reappears in each ad-hoc script.
6. **Second design.** Shared: no — one caller, the person at the terminal. Outside system:
   no. Short note: a one-shot `ask "question"` command was considered. It lost because it
   cannot carry Turns between questions, so follow-ups could not be tried from the CLI.
7. **Current tests.** The CLI tests for `ingest`, `search` and `reset`.
8. **Old code to delete.** none.

### Settings (interface change)

1. **Name and job.** `Settings` holds the configuration read from the environment.
2. **What it hides.** Reading `.env` and environment variables, and the defaults.
3. **Interface.** New fields `answer_model: str = "claude-sonnet-5-5"` and
   `answer_max_tokens: int = 1024`. `anthropic_api_key` keeps its empty default. The `chat`
   command, not `Settings`, enforces that it is set.
4. **Test point.** Through the `chat` command tests and the `ClaudeLLM` tests, which read
   the values passed in.
5. **Deletion test.** Delete the two fields and the model ID and ceiling get hard-coded in
   the adapter or the CLI, against "the model set in one place" (ADR-0011).
6. **Second design.** Shared: no — read by the CLI factory only. Outside system: no. Short
   note: making `anthropic_api_key` required at `Settings` load was considered. It lost
   because `ingest`, `search` and `reset` would then fail without a key they do not use.
7. **Current tests.** none directly. The CLI tests cover it indirectly.
8. **Old code to delete.** none.

### Search core — `search` (inside change: none)

Used by `answer`. Its interface and implementation do not change.

- **Current tests.** The search tests and the `search` CLI tests.
- **Old code to delete.** none.

## Testing Decisions

A good test checks what a caller observes at the module's interface: the Answer's text,
Citations, `found` flag and token counts, plus what `FakeLLM` was asked. Tests must not call
graph nodes directly and must not reach into the Anthropic client from `answer` tests.
Node-level tests would pin the tests to the graph's current shape, so adding a node later
would break tests while nothing a caller sees has changed.

The Safety Floor holds before work starts: the existing suite (55 tests) runs and passes, and
covers `search`, the only existing module `answer` depends on. No refactor of existing code is
planned, so no characterization test is needed.

Test points:

- `answer` — with `FakeEmbedder`, `FakeVectorStore` and `FakeLLM` injected.
- `ClaudeLLM` — at its own interface, with the Anthropic client patched.
- `chat` — through `CliRunner`, with the factory functions patched.

Prior art: the existing ingest and search tests (fakes injected, asserts on returned values
and on calls the fakes recorded), the adapter tests (client patched, asserts on what is sent
and read), and the CLI tests (factories patched, asserts on output and exit code).

`answer` test cases:

- Matching Chunks return an Answer whose Citations are only the marked Hits.
- Markers are renumbered to Citation order, and a repeated marker gives one Citation.
- A marker that points at a Chunk never sent is dropped from Citations and text.
- A reply with no markers returns `found` true and an empty Citation list.
- A reply containing `NOT_IN_DOCUMENTS` returns `found` false, empty Citations, and the
  friendly sentence with no marker text.
- Zero Hits and no history return `found` false, and `FakeLLM` is never called.
- Zero Hits with history run the rewrite only; the answer call is skipped.
- No history skips the rewrite step.
- History runs the rewrite step, and the rewrite prompt contains the earlier Turns.
- The search runs on the Rewritten question, not the raw follow-up.
- Only the last 6 Turns reach the rewrite prompt.
- The numbered Chunks in the answer prompt carry their Document name and page. Prompt asserts
  check that the prompt contains the facts, never its exact wording.
- `top_k` is honoured when passed.
- Token counts are summed over the rewrite and answer calls.
- `LLMError` from the fake is raised, not swallowed.

`ClaudeLLM` test cases: sends the configured model, `max_tokens`, system and user prompt;
reads the text and both token counts from the reply; turns an Anthropic exception into
`LLMError`.

`chat` test cases: prints the text, numbered Citations trimmed to about 200 characters, and
token counts; passes earlier Turns to the next question; prints an error and continues;
exits 1 with a message when the API key is empty; exits 0 on `exit` and on end of input.

One manual end-to-end run against a real Document and the real Claude is part of the first
ticket, because only a real call proves the model ID is accepted.

## Out of Scope

- The eval script — 10 to 20 scored questions. Its own phase, with its own scoring decision.
- A score cut-off before the Claude call. Deferred until the eval script shows a need.
- The HTTP endpoint and the web chat page. Phase 3; both call `answer`. The endpoint will be
  designed against RFC 9110 (HTTP semantics) and RFC 9457 (problem details for errors).
- The deploy to Hugging Face Spaces. After Phase 2.
- Retries and rate-limit handling on the Claude call.
- A per-session spend cap.
- Streaming the Answer token by token.
- Prompt caching.
- Showing the Rewritten question to the person.
- Non-PDF Documents, auth, and multi-user work.

## Further Notes

- The fast tests prove the plumbing: numbering, markers, refusal, history, token counts. They
  do not prove answer quality, because `FakeLLM` returns scripted text. Quality is the eval
  script's job.
- LangGraph was chosen partly as a learning goal, against the lighter plain-function option.
  ADR-0007 records that, together with the two conditional edges the graph earns.
- Suggested ticket order: (1) the real answer path with Citations and `chat`, reaching the
  real Claude on day one; (2) grounding and failure cases — refusal, zero Hits, bad markers,
  `LLMError`, token counts; (3) follow-ups — rewrite, 6-Turn window.
- A bad rewrite poisons the search for that turn, and the Answer does not show it
  (ADR-0010). Watch for this in manual runs.
