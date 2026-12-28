# Product

## Register

brand

## Users

The main users are hiring managers: recruiters and engineering leads. They open the app from a portfolio link and judge it in a few minutes. They upload a PDF or use a sample, ask two or three questions, and decide if the builder can ship real LLM systems.

Their context is evaluation, not daily work. They are skeptical, short on time, and they have seen many AI demos. The first screen must show what the tool does and let them try it at once.

## Product Purpose

Chat With Your Docs lets a person upload their own Documents and ask questions about them. The tool answers only from those Documents. Each Answer shows Citations: the Document, the page, and the exact text.

The app is the flagship piece of an AI-engineer portfolio. It exists to prove that the builder can make a real retrieval and agent system, not only call an API.

Success means a hiring manager leaves with three beliefs:

1. The answers are trustworthy, because every claim links to its source text.
2. A professional built this, because it looks and feels product-grade.
3. The engineering is real, because retrieval, grounding, and refusal are visible.

## Brand Personality

Precise, candid, calm.

The voice is a careful researcher. It shows its evidence first and keeps claims small. When the Documents do not hold the answer, it says so plainly and does not guess. It never oversells, never uses hype words, and never uses exclamation marks.

The emotional goal is quiet confidence. The visitor feels that the tool is honest with them.

The closest reference lane is research tools such as Perplexity, Elicit, and Consensus. Take their idea of sources up front, not their visual style.

## Anti-references

- A ChatGPT clone: a grey sidebar, a centered input, and generic chat bubbles.
- An AI SaaS template: purple gradients, glow, sparkles, and hero metrics.
- A tutorial demo: Streamlit defaults, the raw Tailwind starter, and unstyled forms.
- A dark hacker theme: neon on black and terminal cosplay.

## Design Principles

1. Evidence first. A Citation is as important as the Answer text. The design makes the source easy to see and easy to check.
2. Honest about limits. "Not in your Documents" is a designed state with the same care as a good Answer.
3. Show the machinery, calmly. Make retrieval and grounding visible to a technical reader without noise for everyone else.
4. Earn trust in the first minute. A visitor gets from landing to a cited Answer with no setup and no explanation needed.
5. Practice what you preach. A tool about precision has precise copy, alignment, and states.

## Accessibility & Inclusion

Meet WCAG 2.2 AA:

- Text and UI contrast meet AA ratios in every theme.
- Every action works with a keyboard, with visible focus states.
- Screen readers announce new Answers and Citations, and every control has a label.
- Motion respects `prefers-reduced-motion`.
- Color is never the only signal, for example for grounded versus refused Answers.
