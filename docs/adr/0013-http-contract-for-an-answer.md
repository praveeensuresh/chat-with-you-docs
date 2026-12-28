# ADR-0013: The HTTP contract for an Answer

**Date**: 2026-12-29
**Status**: accepted
**Deciders**: Praveen, AI assistant

## Context

The chat page needs an HTTP front door to the answer step. Before this phase, only the
`chat` command could reach `answer`. The page and any later client must share one contract.
The contract must keep a refusal apart from a failure (ADR-0008, ADR-0011). The page must be
able to read every error, so every error reply needs CORS headers (ADR-0001). The status codes
and the error body follow the current RFCs: RFC 9110 for HTTP semantics and RFC 9457 for
problem details. RFC 9457 obsoletes RFC 7807.

## Decision

The backend has one route, `POST /answers`. It takes a question and the recent Turns as JSON.
It returns one Answer as JSON, or one problem details object.

### Method

RFC 9110 §9.3.3 says: "The POST method requests that the target resource process the
representation enclosed in the request according to the resource's own specific semantics."
The route processes a question and stores nothing. RFC 9110 §9.3.3 asks for `201` only "If one
or more resources has been created on the origin server". So a success is `200`, not `201`.

### Request and reply

- Request body (`application/json`): `question` (string) and `history` (a list of
  `{question, answer}`, oldest first).
- Limits: `question` is 1 to 2,000 characters after the server trims whitespace. `history`
  holds at most 6 Turns. Each Turn `question` and `answer` is at most 4,000 characters.
- The server sets `top_k`. A `top_k` field in the body has no effect.
- Reply body (`200`, `application/json`): `text`, `found`, `citations` (a list of
  `{document_name, page, text}`), `input_tokens` and `output_tokens`. A Citation has no
  `score`.

### Status codes

| Status | When | RFC 9110 |
|--------|------|----------|
| `200` | An Answer, a refusal included | §9.3.3 |
| `422` | The body breaks the schema or a limit | §15.5.21 |
| `502` | `LLMError` from the Claude call | §15.6.3 |
| `503` | The API key is not set, or `StoreError` from the store | §15.6.4 |
| `500` | Any other exception | §15.6.1 |

- `422`: RFC 9110 §15.5.21 says the server "understands the content type of the request
  content ... and the syntax of the request content is correct, but it was unable to process
  the contained instructions." A blank question or a seventh Turn is valid JSON with content
  the server will not process.
- `500`: RFC 9110 §15.6.1 says the server "encountered an unexpected condition that prevented
  it from fulfilling the request." This is a bug in our code.
- `503`: RFC 9110 §15.6.4 says the server "is currently unable to handle the request due to a
  temporary overload or scheduled maintenance, which will likely be alleviated after some
  delay." A Qdrant outage and a missing key are both temporary and fixed without a code change.
  `/health` still returns `200` while the key is missing.
- `502`: RFC 9110 §15.6.3 says the server, "while acting as a gateway or proxy, received an
  invalid response from an inbound server it accessed while attempting to fulfill the
  request." We read this as follows. For the Claude call, the backend acts as a gateway to
  Claude. A failed Claude call is a bad reply from that inbound server. The page can then tell
  "Claude failed" from "our code failed". If a reviewer reads §15.6.3 strictly, as a rule for
  proxies only, the fallback is `500` for `LLMError`. That change touches one line in the route
  and no client logic, because the page shows every problem the same way.

### Problem details

Every error reply uses `application/problem+json`. This includes FastAPI's validation errors
and Starlette's `404` and `405`. RFC 9457 §3 says: "When serialized in a JSON document, that
format is identified with the 'application/problem+json' media type." The members are `type`,
`title`, `status` and `detail`. There is no `instance` member.

- `type` is `about:blank`. RFC 9457 §4.2.1 says `about:blank` "indicates that the problem has
  no additional semantics beyond that of the HTTP status code." The same section says "the
  title SHOULD be the same as the recommended HTTP status phrase for that code". So `title` is
  the status phrase, for example "Bad Gateway". The `422` title is "Unprocessable Content", the
  RFC 9110 phrase. Python 3.12 still gives the old phrase, so the code sets it by hand.
- `status` equals the response status. RFC 9457 §3.1.2 says: "Generators MUST use the same
  status code in the actual HTTP response".
- `detail` tells the person what to do. RFC 9457 §3.1.4 says it "ought to focus on helping the
  client correct the problem, rather than giving debugging information." The `422` detail
  names the field and the limit.
- No exception text and no stack trace. RFC 9457 §5 says generators "are encouraged to avoid
  making implementation details such as a stack dump available through the HTTP interface".
  The server writes the exception to its own log.

### CORS on errors

The route turns `LLMError`, `StoreError` and any other exception into a problem reply itself.
Starlette's outermost error layer sits outside the CORS layer. A reply built there has no CORS
headers, so the browser hides it as a network failure. The validation, `404` and `405`
handlers run inside the CORS layer, so their replies carry CORS headers too.

## Alternatives Considered

### Alternative 1: `GET /answers?question=...`
- **Pros**: easy to try in a browser address bar.
- **Cons**: the Turns do not fit well in a query string. RFC 9110 §9.3.1 says "content received in
  a GET request has no generally defined semantics".
- **Why not**: the request carries a body by design.

### Alternative 2: FastAPI's default error bodies
- **Pros**: no handler code.
- **Cons**: three shapes (`{"detail": [...]}` for `422`, `{"detail": "Not Found"}` for `404`,
  plain text for `500`). The `422` body echoes the input. The default `500` reply has no CORS
  headers.
- **Why not**: the page would need one parser per shape, and some errors would look like
  network failures.

### Alternative 3: `500` for every failure
- **Pros**: no reading of §15.6.3 to defend.
- **Cons**: the page and the log cannot tell a Claude outage from our bug.
- **Why not**: `502` and `503` say "try again later"; `500` says "report a bug". That split
  is useful, and the `500` fallback stays open.

### Alternative 4: Our own problem type URIs
- **Pros**: a client could react to each problem by its `type`.
- **Cons**: URIs to host and keep stable. The page has no use for them now.
- **Why not**: `about:blank` plus the status code is enough for one page.

## Consequences

### Positive
- The page has one error path: read `title` and `detail`, show them, offer "Try again".
- A refusal is a `200`, so it never looks like a failure (ADR-0008).
- The limits cap what one request can cost.
- No exception text leaves the server.

### Negative
- The route holds a small title map and handlers for validation, `404` and `405`.
- Two files need a ruff `BLE001` exception for a broad `except`. `app/main.py` turns any
  unknown failure into a `500` problem. `app/pipeline/adapters.py` turns every Qdrant client
  failure into a `StoreError`, because the client raises many unrelated exception classes.

### Risks
- A reviewer may reject the `502` reading. Mitigation: the `500` fallback is one line.
- A new FastAPI or Starlette version may move its error layers. Mitigation: the route tests
  check CORS headers on `200`, `422` and `502` replies.
