"use client";

import { useEffect, useState, type FormEvent, type KeyboardEvent } from "react";
import { AnswerText } from "@/components/AnswerText";
import { askForAnswer, type Answer, type Problem } from "@/lib/askForAnswer";

type Item = { question: string; answer?: Answer; problem?: Problem };

const KEY_CLASS =
  "min-h-12 shrink-0 rounded-input border border-rule-2 bg-key-face px-6 font-display text-[0.9375rem] font-medium text-ink shadow-key transition-transform duration-[120ms] ease-[cubic-bezier(0.25,1,0.5,1)] hover:-translate-y-px active:translate-y-[3px] active:shadow-key-press disabled:translate-y-0 disabled:cursor-not-allowed disabled:bg-paper-3 disabled:text-muted disabled:shadow-none";

export default function Home() {
  const [items, setItems] = useState<Item[]>([]);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    window.scrollTo({ top: document.documentElement.scrollHeight });
  }, [items]);

  async function ask(question: string, shown: Item[]) {
    const turns = shown.flatMap((item) =>
      item.answer ? [{ question: item.question, answer: item.answer.text }] : [],
    );
    setPending(true);
    setItems([...shown, { question }]);
    const result = await askForAnswer(question, turns);
    setItems([
      ...shown,
      result.ok ? { question, answer: result.answer } : { question, problem: result.problem },
    ]);
    if (result.ok) setDraft((typed) => (typed.trim() === question ? "" : typed));
    setPending(false);
  }

  function send() {
    const question = draft.trim();
    if (!question || pending) return;
    ask(question, items);
  }

  function retry(index: number) {
    if (pending) return;
    ask(
      items[index].question,
      items.filter((_, other) => other !== index),
    );
  }

  function startOver() {
    setItems([]);
    setDraft("");
    document.getElementById("question")?.focus();
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    send();
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      send();
    }
  }

  return (
    <>
      <header className="sticky top-0 z-[var(--z-sticky)] border-b border-rule bg-paper">
        <div className="mx-auto flex h-16 max-w-[calc(68ch+2*var(--gutter))] items-center justify-between gap-4 px-[var(--gutter)]">
          <p className="font-display text-[1.125rem] font-semibold tracking-[-0.02em] text-ink">
            Chat With Your Docs
          </p>
          <button
            type="button"
            onClick={startOver}
            disabled={pending}
            className={KEY_CLASS}
          >
            New conversation
          </button>
        </div>
      </header>

      <main className="mx-auto w-full max-w-[calc(68ch+2*var(--gutter))] flex-1 px-[var(--gutter)] pt-[72px] pb-48">
        {items.length === 0 ? (
          <section className="flex flex-col gap-6">
            <h1 className="max-w-[16ch] text-[clamp(2.5rem,5vw,3.75rem)] leading-[1.02]">
              Ask your Documents. See the page behind every answer.
            </h1>
            <p className="max-w-[52ch] text-[1.0625rem] leading-[1.6] text-ink-2">
              Answers come only from the PDFs you ingested. When they do not hold the answer, the
              page says so.
            </p>
          </section>
        ) : (
          <ol className="flex flex-col" aria-label="Conversation">
            {items.map((item, index) => (
              <li
                key={index}
                className="flex flex-col gap-3 border-t border-rule py-10 first:border-t-0 first:pt-0"
              >
                <h2 className="max-w-none font-display text-[1.125rem] leading-[1.3] font-medium tracking-normal text-ink">
                  {item.question}
                </h2>
                <div aria-live="polite">
                  {item.answer ? (
                    <AnswerView answer={item.answer} />
                  ) : item.problem ? (
                    <ProblemView
                      problem={item.problem}
                      pending={pending}
                      onRetry={() => retry(index)}
                    />
                  ) : (
                    <Thinking />
                  )}
                </div>
              </li>
            ))}
          </ol>
        )}
      </main>

      <form
        onSubmit={onSubmit}
        className="fixed inset-x-0 bottom-0 z-[var(--z-sticky)] border-t border-rule bg-paper"
      >
        <div className="mx-auto flex max-w-[calc(68ch+2*var(--gutter))] items-end gap-3 px-[var(--gutter)] py-4">
          <label htmlFor="question" className="visually-hidden">
            Your question
          </label>
          <textarea
            id="question"
            rows={1}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Ask about your Documents"
            className="min-h-12 max-h-[calc(5lh+26px)] flex-1 resize-none overflow-y-auto rounded-input border border-rule-2 bg-paper px-4 py-3 leading-[1.4] text-ink [field-sizing:content] placeholder:text-muted focus:border-accent"
          />
          <button
            type="submit"
            disabled={pending || !draft.trim()}
            className="h-12 shrink-0 rounded-input bg-accent px-6 font-display text-[0.9375rem] font-medium text-paper shadow-key-accent transition-transform duration-[120ms] ease-[cubic-bezier(0.25,1,0.5,1)] hover:-translate-y-px hover:bg-accent-deep active:translate-y-[3px] active:shadow-key-press disabled:translate-y-0 disabled:cursor-not-allowed disabled:bg-paper-3 disabled:text-muted disabled:shadow-none"
          >
            Ask
          </button>
        </div>
      </form>
    </>
  );
}

function AnswerView({ answer }: { answer: Answer }) {
  if (!answer.found) {
    return (
      <div className="flex max-w-[68ch] gap-3 rounded-card bg-not-in-docs-wash px-6 py-4">
        <svg
          aria-hidden="true"
          viewBox="0 0 20 20"
          className="mt-0.5 size-5 shrink-0 text-not-in-docs"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
        >
          <path d="M5 2.75h6.5L15 6.25v11H5z" />
          <path d="M11.5 2.75v3.5H15M7.75 10.5h4.5" />
        </svg>
        <div className="flex flex-col gap-1">
          <p className="font-display text-[1.125rem] leading-[1.3] font-medium text-ink">
            Your Documents do not answer this.
          </p>
          <p className="leading-[1.6] text-ink-2">{answer.text}</p>
        </div>
      </div>
    );
  }
  return <AnswerText text={answer.text} citations={answer.citations} />;
}

function ProblemView({
  problem,
  pending,
  onRetry,
}: {
  problem: Problem;
  pending: boolean;
  onRetry: () => void;
}) {
  return (
    <div className="flex max-w-[68ch] flex-col items-start gap-4 rounded-card border border-rule-2 px-6 py-4">
      <div className="flex gap-3">
        <svg
          aria-hidden="true"
          viewBox="0 0 20 20"
          className="mt-0.5 size-5 shrink-0 text-ink"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
        >
          <path d="M10 2.75 17.75 16.5H2.25z" strokeLinejoin="round" />
          <path d="M10 8v4M10 14.25v.5" strokeLinecap="round" />
        </svg>
        <div className="flex flex-col gap-1">
          <p className="font-display text-[1.125rem] leading-[1.3] font-medium text-ink">
            {problem.title}
          </p>
          {problem.detail ? <p className="leading-[1.6] text-ink-2">{problem.detail}</p> : null}
        </div>
      </div>
      <button type="button" onClick={onRetry} disabled={pending} className={KEY_CLASS}>
        Try again
      </button>
    </div>
  );
}

function Thinking() {
  return (
    <p className="flex items-center gap-2 font-display text-[0.875rem] leading-[1.3] font-medium text-muted">
      Searching your Documents
      <span aria-hidden="true" className="flex gap-1">
        <span className="size-1 animate-pulse bg-muted" />
        <span className="size-1 animate-pulse bg-muted [animation-delay:150ms]" />
        <span className="size-1 animate-pulse bg-muted [animation-delay:300ms]" />
      </span>
    </p>
  );
}
