"use client";

import { useState } from "react";

import type { SummaryInfo } from "@/lib/types";

interface Props {
  summary: SummaryInfo | null;
  messageCount: number;
}

/**
 * What the bot remembers of the part of the chat it no longer sends verbatim.
 *
 * Collapsible, and collapsed is the quiet default: it is the most interesting
 * panel here while learning, but it should not permanently eat a third of the
 * screen once you have seen it work.
 */
export function MemoryPanel({ summary, messageCount }: Props) {
  const [open, setOpen] = useState(false);
  const hasNotes = Boolean(summary?.summary);

  return (
    <section className="shrink-0 border-t border-line-soft bg-black/20">
      <button
        onClick={() => setOpen((value) => !value)}
        className="flex w-full items-center gap-2 px-4 py-2 text-left transition hover:bg-white/[0.02]"
      >
        <Chevron open={open} />

        <span className="text-[11px] font-semibold uppercase tracking-wider text-ink-faint">
          Memory
        </span>

        {hasNotes ? (
          <span className="rounded-full bg-accent/15 px-2 py-0.5 text-[10px] font-medium text-accent-soft">
            {summary!.tokens} tokens of notes
          </span>
        ) : (
          <span className="rounded-full bg-white/[0.05] px-2 py-0.5 text-[10px] text-ink-faint">
            nothing summarized
          </span>
        )}

        <span className="ml-auto text-[11px] text-ink-faint">
          {messageCount} message{messageCount === 1 ? "" : "s"}
        </span>
      </button>

      {open && (
        <div className="animate-rise px-4 pb-3">
          {hasNotes ? (
            <>
              <pre className="max-h-40 overflow-y-auto whitespace-pre-wrap rounded-lg border border-line bg-black/40 p-3 font-mono text-[11px] leading-relaxed text-ink-dim">
                {summary!.summary}
              </pre>
              <p className="mt-1.5 text-[11px] text-ink-faint">
                Covers everything up to message #{summary!.last_message_id}.
                Newer turns are still sent in full.
              </p>
            </>
          ) : (
            <p className="rounded-lg border border-dashed border-line px-3 py-4 text-center text-[11px] text-ink-faint">
              {summary?.detail ??
                "The whole conversation still fits in the budget, so there is nothing to summarize yet."}
            </p>
          )}
        </div>
      )}
    </section>
  );
}

function Chevron({ open }: { open: boolean }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={`size-3 text-ink-faint transition-transform ${open ? "rotate-90" : ""}`}
    >
      <path d="m9 6 6 6-6 6" />
    </svg>
  );
}
