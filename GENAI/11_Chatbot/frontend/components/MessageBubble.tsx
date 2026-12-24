"use client";

import { useState } from "react";

import { Markdown } from "@/components/Markdown";
import type { Message } from "@/lib/types";

interface Props {
  message: Message;
  /** True while this bubble is still being written by the model. */
  streaming?: boolean;
}

export function MessageBubble({ message, streaming = false }: Props) {
  const isUser = message.role === "user";
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1400);
    } catch {
      /* blocked outside a secure context */
    }
  };

  return (
    <div
      className={`group flex animate-rise gap-3 ${
        isUser ? "flex-row-reverse" : "flex-row"
      }`}
    >
      <Avatar isUser={isUser} />

      <div className={`flex min-w-0 max-w-[76%] flex-col ${isUser ? "items-end" : "items-start"}`}>
        <div
          className={`min-w-0 rounded-2xl px-4 py-2.5 ${
            isUser
              ? "rounded-tr-sm bg-accent text-white shadow-lg shadow-accent/20"
              : "rounded-tl-sm border border-line bg-surface-raised text-ink"
          } ${message.pending ? "opacity-60" : ""}`}
        >
          {isUser ? (
            // The user's own text is shown verbatim: they typed it, and
            // rendering it as Markdown would mangle anything with * or _ in it.
            <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
              {message.content}
            </p>
          ) : (
            <Markdown content={message.content} />
          )}

          {streaming && (
            <span className="ml-0.5 inline-block h-3.5 w-[3px] animate-caret rounded-full bg-accent-soft align-middle" />
          )}
        </div>

        {/* Metadata row, revealed on hover so it is available without being
            constant visual noise. */}
        <div
          className={`mt-1 flex items-center gap-2 px-1 text-[11px] text-ink-faint opacity-0 transition group-hover:opacity-100 ${
            isUser ? "flex-row-reverse" : ""
          }`}
        >
          {message.created_at && <time>{formatTime(message.created_at)}</time>}
          {!message.pending && (
            <button onClick={copy} className="transition hover:text-ink-dim">
              {copied ? "Copied" : "Copy"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function Avatar({ isUser }: { isUser: boolean }) {
  return (
    <div
      className={`mt-0.5 grid size-7 shrink-0 place-items-center rounded-lg text-[11px] font-semibold ${
        isUser
          ? "bg-accent/15 text-accent-soft"
          : "bg-white/[0.06] text-ink-dim"
      }`}
      aria-hidden
    >
      {isUser ? "You" : "AI"}
    </div>
  );
}

/**
 * SQLite stores CURRENT_TIMESTAMP as "YYYY-MM-DD HH:MM:SS" in UTC with no zone
 * marker, which browsers parse as local time -- showing an answer as hours old
 * the moment it arrives. The Z is what makes it read correctly.
 */
function formatTime(timestamp: string): string {
  const date = new Date(timestamp.replace(" ", "T") + "Z");
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
