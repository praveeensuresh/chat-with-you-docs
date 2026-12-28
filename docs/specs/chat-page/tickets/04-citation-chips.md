<!-- Published as GitHub issue #22: https://github.com/praveeensuresh/chat-with-you-docs/issues/22 -->

# Ticket 4: Citation chips with a proof popover

## Parent

Spec: Web chat with Citation chips (local) — #18.

## What to build

The Answer reads like NotebookLM: formatted text, with a small number chip in place of each
`[n]` marker. A chip opens a popover with the Document name, the page and the full Chunk text.

- `AnswerText` renders the Answer as Markdown with `react-markdown` (new frontend
  dependency), raw HTML off. Each valid `[n]` becomes a `CitationChip` through the
  renderer's link override. A marker with no Citation renders as plain text.
- `CitationChip` is a real `button` with the accessible name "Citation n". Hover or
  keyboard focus opens the popover; click or tap toggles it; Escape closes it and keeps focus
  on the chip. The pointer can move into the popover; no timer closes it (WCAG 2.2 SC 1.4.13).
- The popover shows Document name, page and the full Chunk text in a box with a maximum height
  that scrolls. No "View source" link.
- Style the chips and popover with the `impeccable` skill, in the same design as ticket 1. The chip
  looks like a bracketed blue mono marker on the grounded wash (`DESIGN.md`). No source list under
  the Answer.

## Modules

- Answer renderer — `AnswerText` (new interface). Test point: the manual browser run.
- Citation chip — `CitationChip` (new interface). Test point: the manual browser run.
- Chat page — `/` route, `Home` (inside change: renders `AnswerText`). Test point: the
  manual browser run.

## Acceptance criteria

- [ ] Markdown bold, lists and paragraphs render; raw HTML in the text shows as text and does not run.
- [ ] Each `[n]` marker shows as chip n; a repeated marker shows the same number.
- [ ] Hover opens the popover; moving the pointer into it keeps it open.
- [ ] Tab reaches each chip and focus opens it; Escape closes it and focus stays on the chip.
- [ ] At a phone width, a tap opens and a second tap closes the popover.
- [ ] The popover shows Document name, page and the full Chunk text, and scrolls when long.
- [ ] A screen reader announces "Citation n".
- [ ] `pnpm lint` and `pnpm build` pass.
- [ ] Tests call each module only at its agreed test point.
- [ ] Old code is deleted: the plain-text Answer rendering from ticket 1.

## Blocked by

- #21 — Ticket 3: Honest failures: problem details from the backend to the page.
