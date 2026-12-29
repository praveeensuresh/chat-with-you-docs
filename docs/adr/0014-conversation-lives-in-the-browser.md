# ADR-0014: The Conversation lives in the browser

**Date**: 2026-12-29
**Status**: accepted
**Deciders**: Praveen, AI assistant

## Context

A follow-up question needs the earlier Turns of its Conversation (ADR-0010). The `chat`
command keeps the Turns in a list in its own process. The web page talks to the backend over
HTTP, so something must keep the Turns between two requests. The phase runs on one machine,
for one person at a time, with no login. The backend restarts often during development.

## Decision

The page keeps the Conversation in React state. The server remembers nothing.

- The page adds a Turn only after an Answer arrives. A refusal is an Answer, so it is added.
  A failed question is not added.
- Each request sends the question and the last 6 Turns. The answer step uses only the last 6
  Turns for the rewrite (ADR-0010), so more would cost bytes and give nothing.
- "New conversation" clears the Turns. A page reload clears them too.
- The server checks the Turns against the limits in ADR-0013 and passes them to `answer`.

## Alternatives Considered

### Alternative 1: Store Conversations on the server, keyed by an id
- **Pros**: a short request body; a later feature could list past Conversations.
- **Cons**: needs a store, an id, expiry and cleanup. A restart loses the Conversations unless
  they go to a database. Two tabs need two ids.
- **Why not**: no feature needs a stored Conversation in this phase.

### Alternative 2: Keep the Turns in `sessionStorage`
- **Pros**: a reload keeps the Conversation.
- **Cons**: more code, and a stale Conversation can return after a backend change.
- **Why not**: a reload that starts fresh is normal for a demo and needs no code.

### Alternative 3: Send all Turns and let the server trim them
- **Pros**: the page does not need to know the window size.
- **Cons**: the request grows without a limit.
- **Why not**: ADR-0013 caps `history` at 6 Turns. The page sends only what the server uses.

## Consequences

### Positive
- The server stays stateless. A restart loses nothing a person can see.
- Each request holds all it needs, so a test needs only one request.
- The page and the `chat` command keep the Turns the same way: in the client.

### Negative
- A client can send Turns that never happened. The answer is still built only from the
  Documents, so this changes the rewrite and nothing else.
- Every request carries up to 6 Turns of text.

### Risks
- A later multi-user deploy may want saved Conversations. Mitigation: that phase can add a
  store behind the same request shape, or supersede this ADR.
