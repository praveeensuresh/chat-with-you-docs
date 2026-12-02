# Ticket 3: Follow-up questions

Turn the single-question session into a conversation. Source spec:
`docs/specs/answer-step/grounded-answer-with-citations.md` (GitHub issue #6). Follows
ADR-0010 (follow-ups by rewriting) and ADR-0007 (the graph's conditional edges).

## Parent

Spec: Grounded answer with Citations (CLI chat) — GitHub issue #6.

## What to build

A person asks a question, gets an Answer, then asks "what about the second one?" in normal
words and gets a sensible Answer about the second one.

Behaviour it makes work:

- `answer` reads the recent Turns it was given. A Turn is one question plus the answer
  text that followed it; Citations are not carried.
- When history is present, a rewrite step turns the question into a Rewritten question
  that stands on its own, and the search runs on that — never on the raw follow-up.
- When there is no history, the rewrite step is skipped entirely, so the first question of
  a session does not pay for a model call that does nothing. In the graph this is the
  second conditional edge.
- Only the last 6 Turns are read. The `chat` loop keeps the whole conversation for display
  and hands it over; `answer` takes the tail.
- The rewrite uses the same model as the answer call. Its prompt does one job — restate
  the question using the recent Turns and change nothing else.

## Acceptance criteria

- [ ] A first question, with no history, does not run the rewrite step.
- [ ] A follow-up question runs the rewrite step, and the prompt the LLM seam received
      contains the earlier Turns. Assertions check the prompt contains those facts, never
      its exact wording.
- [ ] The search runs on the Rewritten question, not the raw follow-up.
- [ ] Only the last 6 Turns reach the rewrite prompt, however long the conversation.
- [ ] The history carries question and answer text only, with no Citations in it.
- [ ] In a real `chat` session against a real Document, a follow-up written in normal
      words is answered correctly.

## Blocked by

- Ticket 2: Make the Answer honest.
