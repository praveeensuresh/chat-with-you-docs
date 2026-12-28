---
name: Chat With Your Docs
description: Ask questions about your own PDFs and get answers that cite the exact page and text.
colors:
  paper: "oklch(98.6% 0.005 250)"
  paper-2: "oklch(96.2% 0.008 252)"
  paper-3: "oklch(93% 0.011 252)"
  ink: "oklch(21% 0.028 262)"
  ink-2: "oklch(36% 0.022 260)"
  muted: "oklch(50% 0.018 258)"
  rule: "oklch(90% 0.009 252)"
  rule-2: "oklch(83% 0.012 252)"
  graphite: "oklch(21% 0.024 262)"
  graphite-2: "oklch(26.5% 0.026 262)"
  graphite-ink: "oklch(93% 0.010 250)"
  graphite-muted: "oklch(69% 0.022 256)"
  ink-blue: "oklch(42% 0.12 262)"
  ink-blue-deep: "oklch(35% 0.11 262)"
  ink-blue-tint: "oklch(76% 0.08 256)"
  key-face: "oklch(99.4% 0.003 250)"
  key-edge: "oklch(80% 0.016 254)"
  grounded-wash: "oklch(95% 0.028 256)"
  grounded-edge: "oklch(60% 0.10 256)"
  not-in-docs: "oklch(50% 0.025 70)"
  not-in-docs-wash: "oklch(95.5% 0.012 70)"
  retrieval: "oklch(48% 0.035 225)"
  retrieval-wash: "oklch(96% 0.012 225)"
typography:
  display:
    fontFamily: "Familjen Grotesk, system-ui, sans-serif"
    fontSize: "clamp(2.5rem, 5vw, 3.75rem)"
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: "-0.028em"
  headline:
    fontFamily: "Familjen Grotesk, system-ui, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.028em"
  title:
    fontFamily: "Familjen Grotesk, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 500
    lineHeight: 1.3
  body:
    fontFamily: "IBM Plex Sans, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "Familjen Grotesk, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.3
  mono:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "\"tnum\" 1"
rounded:
  input: "6px"
  card: "8px"
  cut: "8px"
  cut-l: "16px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "40px"
  2xl: "72px"
components:
  button-primary:
    backgroundColor: "{colors.ink-blue}"
    textColor: "{colors.paper}"
    typography: "{typography.label}"
    rounded: "{rounded.input}"
    padding: "0 24px"
    height: "48px"
  button-primary-hover:
    backgroundColor: "{colors.ink-blue-deep}"
  button-key:
    backgroundColor: "{colors.key-face}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.input}"
    padding: "0 24px"
    height: "48px"
  input-question:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.input}"
    padding: "12px 16px"
    height: "48px"
  citation-marker:
    backgroundColor: "{colors.grounded-wash}"
    textColor: "{colors.ink-blue}"
    typography: "{typography.mono}"
    rounded: "{rounded.cut}"
    padding: "0 6px"
  source-quote:
    backgroundColor: "{colors.grounded-wash}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.card}"
    padding: "16px 24px"
  answer-not-in-docs:
    backgroundColor: "{colors.not-in-docs-wash}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.card}"
    padding: "16px 24px"
  retrieval-panel:
    backgroundColor: "{colors.retrieval-wash}"
    textColor: "{colors.retrieval}"
    typography: "{typography.mono}"
    rounded: "{rounded.card}"
    padding: "16px 24px"
---

# Design System: Chat With Your Docs

## 1. Overview

**Creative North Star: "The Annotated Margin"**

The interface works like a careful reader's margin notes. The Answer is the main text. The Citations, page numbers, and retrieval details sit beside it as exact, checkable notes. Every visual choice makes the evidence easier to see and easier to verify.

The material comes from the Hallmark theme Cobalt (genre modern-minimal, axes light / grotesk-sans / cool), with three changes for this project. The accent is a deep fountain-pen blue, not Cobalt's electric blue. The palette has four named roles, not one signal. The ASCII field is used only to show real retrieval data. The paper is a cool near-white with hairline rules. Familjen Grotesk carries heads and labels, IBM Plex Sans carries reading text, and JetBrains Mono carries machine facts. Motion is responsive: feedback and transitions only.

The code tokens live in `frontend/src/app/tokens.css` (Tailwind 4 `@theme`, written by `theme.mjs scaffold cobalt --scope app`) and the base rules in `frontend/src/app/base.css`. The frontmatter here and `tokens.css` hold the same values. The CSS keeps Cobalt's names for the primary role: `ink-blue` is `--color-accent`, `ink-blue-deep` is `--color-accent-deep`, `ink-blue-tint` is `--color-accent-2`, and `grounded-wash` is `--color-accent-wash`. The other roles have the same name in both files.

The system rejects four things by name: a ChatGPT clone, an AI SaaS template, a tutorial demo, and a dark hacker theme.

**Key Characteristics:**

- Evidence sits next to the claim it supports, never in a hidden panel.
- Color always means something. No decorative color.
- Mono text marks a machine fact. Sans text marks a human sentence.
- Flat surfaces with 1px hairline rules. Only buttons have a physical edge.
- Panels are cut on two opposite corners. Nothing is a pill.
- Spacing has rhythm: tight inside a Turn (8px to 16px), wide between Turns (40px), widest between page sections (72px).
- Reading text caps at 68ch. At 1920px wide the gutters grow, not the measure.

## 2. Colors

A full palette of four named roles, anchored by Ink Blue, on cool neutrals tinted toward hue 250 to 262. Every text color meets WCAG 2.2 AA on Paper: Ink 17:1, Ink Blue 8.3:1, Retrieval 6.2:1, Not in Documents 5.8:1, Muted 5.8:1.

### Primary

- **Ink Blue** (`ink-blue`): the voice of the tool. The primary button, links, Citation numbers, and the focus ring. `ink-blue-deep` is its hover and pressed state. `ink-blue-tint` is the same role on Graphite.

### Secondary

- **Grounded** (`grounded-wash`, `grounded-edge`): the highlight on cited source text and the ground of a Citation marker. `grounded-edge` (3.8:1, for non-text marks only) underlines a claim that has a Citation.

### Tertiary

- **Not in Documents** (`not-in-docs`, `not-in-docs-wash`): a calm warm grey for an Answer where the Documents do not hold the answer. It is the only warm hue in the system, so it reads as different, not as an error.
- **Retrieval** (`retrieval`, `retrieval-wash`): a quiet grey-teal for pipeline details: Hits, scores, Chunk ids, and the Rewritten question.

### Neutral

- **Paper** (`paper`, `paper-2`, `paper-3`): the page, a raised step, and a sunken tray.
- **Ink** (`ink`, `ink-2`, `muted`): body text, secondary text, and labels.
- **Rule** (`rule`, `rule-2`): 1px hairlines on every surface edge and row; `rule-2` for input and button borders.
- **Graphite** (`graphite`, `graphite-2`, `graphite-ink`, `graphite-muted`): the one dark material, for raw Chunk text or a code sample. One graphite band per page at most.

### Named Rules

**The Full Palette Rule.** Four roles, each used on purpose. A color that does not name one of these roles is forbidden.

**The Signal Plus Rule.** Color is never the only signal. Every role also has a label, an icon, or a type change, so the meaning survives color blindness.

**The Not Tech Blue Rule.** Ink Blue stays at chroma 0.12 or lower. If it could be the default link color of any SaaS site, it is too bright.

**The One Warm Hue Rule.** Not in Documents is the only warm color. No other warm accent is allowed.

## 3. Typography

**Display Font:** Familjen Grotesk (with system-ui)
**Body Font:** IBM Plex Sans (with system-ui)
**Label/Mono Font:** JetBrains Mono (with ui-monospace), for machine facts only

**Character:** A tight technical grotesk for heads and a plain, readable sans for Answers. The mono face marks every value the system measured, so a reader can see the machine's part at a glance.

### Hierarchy

- **Display** (600, clamp(2.5rem, 5vw, 3.75rem), 1.02, -0.028em): the one intro statement on first load. Used once per page.
- **Headline** (600, 1.75rem, 1.15): section heads.
- **Title** (500, 1.125rem, 1.3): Document names and the question at the top of a Turn.
- **Body** (400, 1rem, 1.6): Answer text and all prose. Max line length 68ch.
- **Label** (Familjen Grotesk 500, 0.875rem, `muted`): field labels, table heads, status. Sentence case. Never tracked capitals, never mono.
- **Mono** (JetBrains Mono 400, 0.8125rem, tabular figures): page numbers, Hit scores, Chunk ids, file sizes, pipeline steps.

### Named Rules

**The Machine Fact Rule.** Mono is for values the system produced or measured. Never set a human sentence, a label, or a heading in mono.

**The Three Face Rule.** Familjen Grotesk, IBM Plex Sans, and JetBrains Mono. A fourth typeface is forbidden.

**The Quiet Label Rule.** Labels are a step smaller and in `muted`, in sentence case. No eyebrows, no small caps, no letter-spacing.

## 4. Elevation

The system is flat. Depth comes from the three Paper steps and 1px rules. There are two shadows only. A panel takes a faint lift. A button takes a keycap edge that you can press.

### Shadow Vocabulary

- **Panel** (`box-shadow: 0 1px 2px oklch(21% 0.028 262 / 0.06)`): a source quote or retrieval panel on Paper.
- **Key** (`box-shadow: 0 3px 0 0 oklch(80% 0.016 254), 0 6px 8px -4px oklch(21% 0.028 262 / 0.28), inset 0 1px 0 oklch(99.4% 0.003 250 / 0.9)`): secondary buttons.
- **Key, primary** (`box-shadow: 0 3px 0 0 oklch(30% 0.10 262), 0 6px 8px -4px oklch(30% 0.10 262 / 0.45)`): the one primary button.
- **Key, pressed** (`box-shadow: inset 0 1px 2px oklch(21% 0.028 262 / 0.14)`): a button while pressed.

### Named Rules

**The Flat Margin Rule.** Surfaces are flat at rest. If a surface needs a bigger shadow to look separate, fix the spacing or the Paper step instead.

## 5. Components

### Buttons

Keycaps: a real bottom edge that lifts on hover and sinks on press.

- **Shape:** gently curved (6px radius), 48px high, 24px side padding.
- **Primary:** Ink Blue fill, Paper text, Familjen Grotesk 500. One primary button per screen: "Ask" or "Upload".
- **Hover / Focus:** lifts 1px (`transform: translateY(-1px)`) over 120ms, ease-out-quart. Pressed: moves down 3px with the pressed shadow. Focus: a 2px Ink Blue outline at 2px offset that appears at once.
- **Secondary:** key-face fill, Ink text, `rule-2` border, key shadow.
- **Disabled:** Paper-3 fill, Muted text, no shadow, `cursor: not-allowed`.

### Inputs / Fields

- **Style:** the question field. Paper fill, 1px `rule-2` border, 6px radius, 48px minimum height, Body type. It grows to five lines, then scrolls.
- **Focus:** the border changes to Ink Blue, plus the 2px focus outline.
- **Error / Disabled:** an error message in Ink below the field, with an icon. The border does not turn red alone.

### Upload target

- **Style:** a Paper-2 tray with a 1px dashed `rule-2` border, cut corners (16px and 4px), and a Title line: "Drop a PDF here, or choose a file."
- **Drag over:** the border changes to Ink Blue and the panel shadow appears. This is the only state that adds a shadow.
- **Progress:** file name in Title, then the pipeline steps in mono (read, split into Chunks, embed, store), each with a check when it is done.

### Citation marker (signature)

The proof shown with an Answer, inline.

- **Style:** a bracketed number such as `[2]` in mono, Ink Blue on `grounded-wash`, 8px cut corners, placed directly after the claim.
- **Hover / Focus:** the marker and its source quote both take a 1px `grounded-edge` outline, and the claim takes a `grounded-edge` underline. Under reduced motion, the change is instant.
- **Source quote:** below the Answer, one ruled row per Citation. Document name in Title, page number in mono, and the exact Chunk text on `grounded-wash`, capped at 68ch.

### Answer, not in Documents

- **Style:** `not-in-docs-wash` ground, 8px radius, 16px by 24px padding, with an icon and a plain Title: "Your Documents do not answer this."
- **Body:** one sentence on what the search did find, if anything, and a suggestion to rephrase. Never an apology and never a guess.

### Retrieval panel

- **Style:** closed by default under a key-style toggle, "Show retrieval". Open, it is a `retrieval-wash` panel with a ruled table: Chunk id, Document, page, and score, all in mono, with the Rewritten question above the table.
- **ASCII field:** optional. Use it only to draw the Chunks of a Document, lit where the search found Hits. With no real data, show the table only.

### Navigation

- **Style:** a single top bar on Paper with a 1px `rule` bottom edge. The wordmark in Familjen Grotesk 600 on the left, "New conversation" as a secondary key on the right. No sidebar.
- **Mobile:** the same bar. The key keeps a 44px minimum tap target.

## 6. Do's and Don'ts

### Do:

- **Do** put each Citation marker directly after the claim it supports, with the Document name and page number in mono in its source quote.
- **Do** design the "not in Documents" Answer with the same care as a good Answer, on `not-in-docs-wash` with an icon and a plain Title.
- **Do** keep retrieval details (Hits, scores, the Rewritten question) one click away in the Retrieval panel, never hidden completely.
- **Do** let the Answer stream in, and ease every transition out with ease-out-quart (`cubic-bezier(0.25, 1, 0.5, 1)`) over 120ms to 240ms.
- **Do** respect `prefers-reduced-motion`: every state change becomes instant.
- **Do** animate `transform` and `opacity` only.
- **Do** keep 1px hairline rules on every surface edge and table row.

### Don't:

- **Don't** build a ChatGPT clone: a grey sidebar, a centered input, and generic chat bubbles.
- **Don't** use the AI SaaS template: purple gradients, glow, sparkles, and hero metrics.
- **Don't** ship a tutorial demo: Streamlit defaults, the raw Tailwind starter, and unstyled forms.
- **Don't** use a dark hacker theme: neon on black and terminal cosplay.
- **Don't** use Cobalt's electric blue (`oklch(52% 0.19 258)`) or any accent above chroma 0.12.
- **Don't** use a pill shape, a gradient button, or a warm accent other than Not in Documents.
- **Don't** use the ASCII field as decoration. It shows real Chunks and Hits, or it is absent.
- **Don't** use a colored `border-left` or `border-right` greater than 1px to mark a Citation or a callout.
- **Don't** use gradient text, glass blur, or `transition: all`.
- **Don't** use a modal to show a source. Show it inline, next to the claim.
- **Don't** invent a metric, a testimonial, or a logo wall on the intro.
