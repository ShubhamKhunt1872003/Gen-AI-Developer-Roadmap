"use client";

import { useEffect, useRef } from "react";

import { MessageBubble } from "@/components/MessageBubble";
import type { Message } from "@/lib/types";

interface Props {
  messages: Message[];
  streamingText: string;
  sending: boolean;
  onPrompt: (text: string) => void;
}

const SUGGESTIONS = [
  "My name is Shubham. Remember it.",
  "Explain SSE streaming in two sentences.",
  "Write a Python function for the Fibonacci sequence.",
];

export function ChatWindow({
  messages,
  streamingText,
  sending,
  onPrompt,
}: Props) {
  const bottom = useRef<HTMLDivElement>(null);

  // Follow the answer as it is written. Depends on streamingText as well as the
  // message count, or the view would freeze partway through a long reply.
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, streamingText]);

  if (messages.length === 0 && !sending) {
    return (
      <div className="flex flex-1 items-center justify-center px-4">
        <div className="w-full max-w-md text-center">
          <div className="mx-auto mb-4 grid size-12 place-items-center rounded-2xl bg-accent/10 text-accent-soft">
            <svg viewBox="0 0 24 24" fill="none" className="size-6" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round">
              <path d="M21 12a8 8 0 0 1-8 8H7l-4 3V12a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8Z" />
            </svg>
          </div>

          <h2 className="mb-1.5 text-base font-semibold">Start a conversation</h2>
          <p className="mb-5 text-sm text-ink-faint">
            Tell it something about yourself, then shrink the history budget and
            see whether it still remembers.
          </p>

          <div className="flex flex-col gap-1.5">
            {SUGGESTIONS.map((suggestion) => (
              <button
                key={suggestion}
                onClick={() => onPrompt(suggestion)}
                className="rounded-xl border border-line bg-surface px-3.5 py-2.5 text-left text-[13px] text-ink-dim transition hover:border-accent/40 hover:bg-surface-raised hover:text-ink"
              >
                {suggestion}
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-0 flex-1 overflow-y-auto px-4 py-6">
      <div className="mx-auto flex max-w-3xl flex-col gap-5">
        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}

        {/* The in-flight answer is its own bubble, not a message in the list:
            it has no id yet, and the list is replaced wholesale from the server
            once the turn finishes. */}
        {sending && streamingText && (
          <MessageBubble
            message={{ id: -1, role: "assistant", content: streamingText }}
            streaming
          />
        )}

        {sending && !streamingText && <Thinking />}

        <div ref={bottom} />
      </div>
    </div>
  );
}

function Thinking() {
  return (
    <div className="flex animate-rise gap-3">
      <div className="mt-0.5 grid size-7 shrink-0 place-items-center rounded-lg bg-white/[0.06] text-[11px] font-semibold text-ink-dim">
        AI
      </div>
      <div className="flex items-center gap-1.5 rounded-2xl rounded-tl-sm border border-line bg-surface-raised px-4 py-3.5">
        {[0, 160, 320].map((delay) => (
          <span
            key={delay}
            className="size-1.5 animate-bounce rounded-full bg-ink-faint"
            style={{ animationDelay: `${delay}ms` }}
          />
        ))}
      </div>
    </div>
  );
}
