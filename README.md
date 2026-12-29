# Chat With Your Docs

Ask questions about your own PDF documents and get answers that come only from those documents.

The backend loads a PDF, breaks it into chunks, stores them in Qdrant, and finds the right chunks for a question. Claude then writes an Answer from those chunks only, with a numbered Citation for each fact. You can ask from the command line or from a web page on your own machine.

---

## How it works

1. You give it a PDF file.
2. It reads the PDF page by page and cuts each page into small pieces called chunks (about 800 characters each).
3. It turns each chunk into a list of numbers (an embedding) using the `e5-base` model.
4. It stores those numbers in Qdrant (a vector database).
5. When you ask a question, it turns the question into numbers the same way and finds the closest chunks.
6. Claude writes an Answer from those chunks only. Each fact gets a marker such as `[1]` that points to its chunk.
7. If the chunks do not hold the answer, you get a refusal, not a guess.

---

## Setup

### 1. Copy the environment file

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and fill in your values:

```
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=
QDRANT_COLLECTION=documents
EMBEDDING_MODEL=intfloat/e5-base
ANTHROPIC_API_KEY=
```

For local development, leave `QDRANT_URL` as `http://localhost:6333` and `QDRANT_API_KEY` empty.

### 2. Start Qdrant

```bash
docker compose up -d qdrant
```

This starts a local Qdrant server on port 6333. Name the `qdrant` service. A plain `docker compose up -d` also starts the backend container on port 8000, and then `uvicorn` cannot use that port.

### 3. Install backend dependencies

```bash
cd backend
uv sync
```

### 4. Install frontend dependencies

The frontend uses pnpm 10 through corepack (ADR-0012).

```bash
cd frontend
corepack enable
pnpm install
cp .env.local.example .env.local
```

`frontend/.env.local` holds one setting. `NEXT_PUBLIC_API_URL` is the backend URL. Keep it as `http://localhost:8000` for local work. Next.js reads it when the page starts or builds, so restart `pnpm dev` after you change it.

---

## CLI commands

All commands run from inside the `backend/` folder.

---

### `ingest` — Load a PDF into the store

```
uv run python -m app.cli ingest <path-to-pdf>
```

This reads the PDF, splits it into chunks, embeds each chunk, and stores everything in Qdrant.

**Example:**

```bash
uv run python -m app.cli ingest ~/documents/machine-learning-paper.pdf
```

**Output:**

```
Stored 42 chunks from 'machine-learning-paper.pdf'
```

**What it tells you:**

- `42` is the number of chunks that were stored.
- `machine-learning-paper.pdf` is the document name used in search results and citations.

**Error cases:**

```bash
uv run python -m app.cli ingest /tmp/missing.pdf
# File not found: /tmp/missing.pdf

uv run python -m app.cli ingest notes.txt
# Not a PDF file: notes.txt
```

---

### `search` — Ask a question

```
uv run python -m app.cli search "<your question>" [--top-k N]
```

This turns your question into an embedding and finds the closest chunks in the store.

**Example:**

```bash
uv run python -m app.cli search "What is gradient descent?"
```

**Output:**

```
[machine-learning-paper.pdf, page 3] Gradient descent is an optimization algorithm used to minimize a loss function by moving in the direction of the steepest descent...
[machine-learning-paper.pdf, page 7] In practice, stochastic gradient descent (SGD) processes one random sample at a time, which is much faster than computing the full gradient...
[machine-learning-paper.pdf, page 12] The learning rate controls how large each step is during gradient descent. A rate that is too high causes the algorithm to overshoot...
[machine-learning-paper.pdf, page 4] Variants of gradient descent include momentum, RMSProp, and Adam, each designed to speed up convergence...
[machine-learning-paper.pdf, page 9] Batch gradient descent computes the gradient over the entire dataset before taking a step, which is accurate but slow on large datasets...
```

Each line shows: `[document name, page number]` followed by the chunk text.

**Control how many results come back with `--top-k`:**

```bash
uv run python -m app.cli search "What is gradient descent?" --top-k 3
```

**Output:**

```
[machine-learning-paper.pdf, page 3] Gradient descent is an optimization algorithm...
[machine-learning-paper.pdf, page 7] In practice, stochastic gradient descent (SGD)...
[machine-learning-paper.pdf, page 12] The learning rate controls how large each step is...
```

`--top-k` defaults to 5. Set it to any number — if fewer chunks exist than your `--top-k`, all of them are returned.

**When nothing matches:**

```bash
uv run python -m app.cli search "What is the weather like?"
# No results found.
```

---

### `reset` — Wipe the store

```
uv run python -m app.cli reset
```

This deletes all stored chunks from Qdrant and recreates the collection empty. Useful when you want to start fresh.

**Example:**

```bash
uv run python -m app.cli reset
```

**Output:**

```
Store cleared.
```

After a reset, a search returns no results:

```bash
uv run python -m app.cli search "anything"
# No results found.
```

---

### `chat` — Ask questions and get cited Answers

```
uv run python -m app.cli chat [--top-k N]
```

This needs `ANTHROPIC_API_KEY` in `backend/.env`. Type a question at the `>` prompt. Claude answers from your stored chunks only. Ask a follow-up in normal words, such as "what about the second one?". The command keeps the earlier questions and Answers of this chat. Type `exit` or press Ctrl+D to stop.

**Example:**

```
> What is gradient descent?
Gradient descent is an optimization algorithm that minimizes a loss function [1]. The learning rate sets the size of each step [2].
[1] machine-learning-paper.pdf, page 3: Gradient descent is an optimization algorithm used to minimize a loss function...
[2] machine-learning-paper.pdf, page 12: The learning rate controls how large each step is during gradient descent...
Tokens: 1830 in, 64 out
```

- Each `[n]` in the text points to the numbered Citation line under it. The line names the Document, the page and the Chunk text.
- `Tokens` shows what this question cost in Claude input and output tokens.
- When your Documents do not hold the answer, it prints `I could not find the answer in your Documents.`
- When Claude fails, it prints the error and the prompt stays open.

---

## Web chat

The web chat is one page on `http://localhost:3000`. It calls the backend at `POST /answers`. Use three terminals.

1. Start Qdrant from the repo root: `docker compose up -d qdrant`.
2. Start the backend:

   ```bash
   cd backend
   uv run uvicorn app.main:app --reload
   ```

   The server loads the embedding model before it accepts requests. Wait for `Application startup complete.` If Qdrant is not running, the server stops with the error.
3. Start the page:

   ```bash
   cd frontend
   pnpm dev
   ```

4. Open `http://localhost:3000` and ask a question.

If the first `pnpm dev` in a fresh clone shows `next/font/google queries have exactly one entry`, stop it, delete `frontend/.next`, and start it again.

The backend allows requests only from `http://localhost:3000` (CORS). If another app uses port 3000, Next.js picks another port, and the page cannot read the replies. Stop the other app first. `GET http://localhost:8000/health` tells you the server is up. If `ANTHROPIC_API_KEY` is empty, the server still starts, but each question returns a "Service Unavailable" problem.

### Citation chips

Each `[n]` marker in an Answer shows as a small blue chip. Point at a chip, tab to it, or tap it. A popover opens with the Document name, the page and the full chunk text. Press Escape to close it. A repeated number means the same chunk.

### Follow-up questions and "New conversation"

The page keeps the questions and Answers of the current Conversation. It sends the last 6 with each new question, so follow-ups work. The server keeps nothing (ADR-0014). "New conversation" or a page reload starts again.

### Errors

Every error reply uses RFC 9457 problem details (ADR-0013). The page shows the problem title and detail under your question, keeps your text, and offers "Try again".

---

## Re-ingesting a file

You can run `ingest` on the same file more than once. The old chunks are deleted first and then the new ones are written. You will never get duplicate results.

```bash
uv run python -m app.cli ingest ~/documents/report.pdf
# Stored 30 chunks from 'report.pdf'

# Edit the PDF, then re-ingest:
uv run python -m app.cli ingest ~/documents/report.pdf
# Stored 25 chunks from 'report.pdf'
```

The chunk count changed because the edited PDF was shorter. The old 30 chunks are gone.

---

## Running the tests

```bash
cd backend
uv run pytest
```

All tests run fast with no model download, live Qdrant server or Claude call. They use in-memory fakes.

Check the frontend with:

```bash
cd frontend
pnpm lint
pnpm build
```

---

## Project layout

```
backend/
  app/
    cli.py              # Typer CLI (ingest / search / reset / chat)
    main.py             # FastAPI app: GET /health, POST /answers
    wiring.py           # Builds the real adapters for the CLI and the API
    config.py           # Settings read from .env
    pipeline/
      ingest.py         # ingest() front door: PDF -> chunks -> store
      search.py         # search() front door: question -> hits
      answer.py         # answer() front door: question + Turns -> Answer
      adapters.py       # Real e5-base embedder, Qdrant store and Claude LLM
      seams.py          # Protocols (Embedder, VectorStore, LLM) and errors
      fakes.py          # In-memory fakes used in tests
  tests/                # pytest suite, one file per module
frontend/
  src/
    app/page.tsx        # The chat page
    lib/askForAnswer.ts # Calls POST /answers
    components/         # AnswerText (Markdown) and CitationChip
docker-compose.yml      # Runs Qdrant locally
```

---

## Diagrams and decisions

Open these in a browser to see the system as a picture:

- [Architecture](docs/diagrams/architecture.html) — the parts and how they connect.
- [Data flow](docs/diagrams/dataflow.html) — a PDF's path from file to stored Chunk, and a question's path to its Answer.

The written record lives beside them:

- [`CONTEXT.md`](CONTEXT.md) — what each word in this project means.
- [`docs/adr/`](docs/adr/README.md) — every decision, why it was made, and what was rejected.
