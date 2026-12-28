"use client";

import { useEffect, useId, useLayoutEffect, useRef, useState, type FocusEvent, type PointerEvent } from "react";
import type { Citation } from "@/lib/askForAnswer";

const EDGE = 16;
const TOP_BAR = 64;
const BOTTOM_BAR = 96;

export function CitationChip({ number, citation }: { number: number; citation: Citation }) {
  const [open, setOpen] = useState(false);
  const [shift, setShift] = useState(0);
  const [above, setAbove] = useState(false);
  const openAtPress = useRef<boolean | null>(null);
  const wrapper = useRef<HTMLSpanElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const popover = useRef<HTMLSpanElement>(null);
  const refocusing = useRef(false);
  const id = useId();

  useLayoutEffect(() => {
    if (!open || !popover.current || !wrapper.current) return;
    const chip = wrapper.current.getBoundingClientRect();
    const left = chip.left;
    const below = window.innerHeight - chip.bottom - BOTTOM_BAR;
    setAbove(popover.current.offsetHeight > below && chip.top - TOP_BAR > below);
    const overflow = left + popover.current.offsetWidth - (document.documentElement.clientWidth - EDGE);
    setShift(overflow > 0 ? -Math.min(overflow, left - EDGE) : 0);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    function closeOutside(event: globalThis.PointerEvent) {
      if (!wrapper.current?.contains(event.target as Node)) setOpen(false);
    }
    function closeOnEscape(event: globalThis.KeyboardEvent) {
      if (event.key !== "Escape") return;
      setOpen(false);
      if (wrapper.current?.contains(document.activeElement) && document.activeElement !== button.current) {
        refocusing.current = true;
        button.current?.focus();
      }
    }
    document.addEventListener("pointerdown", closeOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  function onPointer(event: PointerEvent, next: boolean) {
    if (event.pointerType === "mouse") setOpen(next);
  }

  function onBlur(event: FocusEvent) {
    if (!wrapper.current?.contains(event.relatedTarget as Node)) setOpen(false);
  }

  function onFocus() {
    if (!refocusing.current) setOpen(true);
    refocusing.current = false;
  }

  function onClick() {
    setOpen(!(openAtPress.current ?? open));
    openAtPress.current = null;
  }

  return (
    <span
      ref={wrapper}
      className="relative inline-block align-baseline"
      onPointerEnter={(event) => onPointer(event, true)}
      onPointerLeave={(event) => onPointer(event, false)}
      onBlur={onBlur}
    >
      <button
        ref={button}
        type="button"
        aria-label={`Citation ${number}`}
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        onFocus={onFocus}
        onPointerDown={() => (openAtPress.current = open)}
        onClick={onClick}
        className="cursor-pointer [border-radius:var(--cut)_0] bg-accent-wash px-1.5 font-outlier text-[0.8125rem] leading-[1.5] text-accent outline-1 outline-transparent hover:outline-grounded-edge aria-expanded:outline-grounded-edge focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
      >
        [{number}]
      </button>
      {open ? (
        <span
          ref={popover}
          id={id}
          style={{ left: shift }}
          className={`absolute z-[var(--z-dropdown)] block w-[min(26rem,calc(100vw-2*var(--edge)))] ${above ? "bottom-full pb-2" : "top-full pt-2"} opacity-100 transition-[opacity,translate] duration-[160ms] ease-[cubic-bezier(0.25,1,0.5,1)] [--edge:16px] starting:opacity-0 ${above ? "starting:translate-y-1" : "starting:-translate-y-1"}`}
        >
          <span className="flex flex-col gap-3 [border-radius:var(--cut-l)_0] border border-rule-2 bg-paper p-4 shadow-card">
            <span className="flex items-baseline justify-between gap-4">
              <span className="min-w-0 font-display text-[1rem] leading-[1.3] font-medium break-words text-ink">
                {citation.document_name}
              </span>
              <span className="shrink-0 font-outlier text-[0.8125rem] text-muted">
                p. {citation.page}
              </span>
            </span>
            <span
              tabIndex={0}
              role="region"
              aria-label={`Text from ${citation.document_name}, page ${citation.page}`}
              className="block max-h-60 overflow-y-auto [border-radius:var(--cut)_0] bg-accent-wash px-4 py-3 text-[0.9375rem] leading-[1.6] whitespace-pre-wrap text-ink"
            >
              {citation.text}
            </span>
          </span>
        </span>
      ) : null}
    </span>
  );
}
