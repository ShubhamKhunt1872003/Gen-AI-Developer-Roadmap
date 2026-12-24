"use client";

import { useRef, useState } from "react";

interface Props {
  disabled: boolean;
  sending: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
}

export function Composer({ disabled, sending, onSend, onStop }: Props) {
  const [text, setText] = useState("");
  const [focused, setFocused] = useState(false);
  const textarea = useRef<HTMLTextAreaElement>(null);

  const submit = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled || sending) return;
    onSend(trimmed);
    setText("");
    // Reset the height too: it was grown to fit the message that just left.
    if (textarea.current) textarea.current.style.height = "auto";
  };

  return (
    <div className="shrink-0 px-4 pb-4 pt-3">
      <div
        className={`mx-auto flex max-w-3xl items-end gap-2 rounded-2xl border bg-surface p-2 transition ${
          focused ? "border-accent/50 shadow-lg shadow-accent/5" : "border-line"
        }`}
      >
        <textarea
          ref={textarea}
          rows={1}
          value={text}
          disabled={disabled}
          placeholder={disabled ? "Pick a conversation first" : "Send a message…"}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          onChange={(event) => {
            setText(event.target.value);
            // Grow with the content, to a ceiling. `auto` first, or the height
            // only ratchets upward as scrollHeight includes the previous value.
            const element = event.target;
            element.style.height = "auto";
            element.style.height = `${Math.min(element.scrollHeight, 180)}px`;
          }}
          onKeyDown={(event) => {
            // Enter sends, Shift+Enter makes a new line -- the convention every
            // chat app has trained people to expect.
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              submit();
            }
          }}
          className="max-h-44 flex-1 resize-none bg-transparent px-2.5 py-2 text-sm text-ink placeholder-ink-faint outline-none disabled:opacity-50"
        />

        {sending ? (
          <button
            onClick={onStop}
            title="Stop generating"
            className="grid size-9 shrink-0 place-items-center rounded-xl border border-line text-ink-dim transition hover:bg-white/5 hover:text-ink"
          >
            <span className="size-2.5 rounded-[2px] bg-current" />
          </button>
        ) : (
          <button
            onClick={submit}
            disabled={disabled || !text.trim()}
            title="Send"
            className="grid size-9 shrink-0 place-items-center rounded-xl bg-accent text-white shadow-lg shadow-accent/20 transition hover:bg-accent-soft disabled:cursor-not-allowed disabled:bg-line disabled:text-ink-faint disabled:shadow-none"
          >
            <svg viewBox="0 0 24 24" fill="none" className="size-4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 19V5M5 12l7-7 7 7" />
            </svg>
          </button>
        )}
      </div>

      <p className="mx-auto mt-1.5 max-w-3xl px-1 text-[11px] text-ink-faint">
        <kbd className="rounded border border-line bg-white/[0.04] px-1 font-sans">Enter</kbd>{" "}
        to send ·{" "}
        <kbd className="rounded border border-line bg-white/[0.04] px-1 font-sans">Shift</kbd>
        +
        <kbd className="rounded border border-line bg-white/[0.04] px-1 font-sans">Enter</kbd>{" "}
        for a new line
      </p>
    </div>
  );
}
