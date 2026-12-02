# Ticket 2: Make the Answer honest

Grounding, the cases where the model or the store gives nothing useful, and visible cost.
Source spec: `docs/specs/answer-step/grounded-answer-with-citations.md` (GitHub issue #6).
Follows ADR-0008 (grounding by prompt rule), ADR-0009 (Citations), ADR-0011 (loud
failures, token ceiling).

## Parent

Spec: Grounded answer with Citations (CLI chat) — GitHub issue #6.

## What to build

The same `chat` session, but now it refuses instead of guessing, never shows an invented
Citation, and tells the person what each turn cost.

Behaviour it makes work:

- The prompt instructs Claude to answer only from the numbered Chunks and to reply with
  the fixed refusal marker when they do not hold the answer. That marker sets `found` to
  false and is replaced with friendly wording before the Answer is returned — the marker
  itself never reaches a person.
- A marker naming a Chunk that was never given is dropped, so a Citation cannot be
  invented.
- A reply with no markers is returned unchanged, `found` true, with an empty Citation
  list.
- A question asked against an empty store returns `found` false without calling Claude at
  all. In the graph this is a conditional edge: no Chunks goes straight to the refusal.
- A failed Claude call raises. It is not caught, not retried, and never disguised as a
  refusal. The `chat` loop prints the error and stays open for the next question.
- The answer call carries the `answer_max_tokens` ceiling.
- After each Answer, `chat` prints the tokens used for that turn, and each printed
  Citation's Chunk text is trimmed to about 200 characters so the screen stays readable.

There is no score cut-off in this ticket. Whether one is needed, and what the number
should be, is the eval script's job in a later phase (ADR-0008).

## Acceptance criteria

- [ ] A refusal reply returns `found` false, an empty Citation list, and friendly wording
      with no marker text anywhere in it.
- [ ] A marker pointing at a Chunk that was never given is dropped from the Citations.
- [ ] A reply with no markers returns `found` true with an empty Citation list.
- [ ] A question against an empty store returns `found` false and the LLM seam is never
      called.
- [ ] A failing Claude call raises out of `answer`, and the `chat` loop prints the error
      and accepts the next question.
- [ ] The answer call sends the configured token ceiling.
- [ ] `chat` prints the tokens used for the turn, and trims each printed Citation's text.
- [ ] Asking a real Document a question it cannot answer produces the refusal, not a
      guess.

## Blocked by

- Ticket 1: Ask a real question, get a real Answer.
