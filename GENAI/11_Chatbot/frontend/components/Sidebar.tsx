"use client";

import type { Conversation } from "@/lib/types";

interface Props {
  conversations: Conversation[];
  activeId: number | null;
  onSelect: (id: number) => void;
  onCreate: () => void;
  onDelete: (id: number) => void;
}

export function Sidebar({
  conversations,
  activeId,
  onSelect,
  onCreate,
  onDelete,
}: Props) {
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-center gap-2.5 px-4 py-4">
        <div className="grid size-8 place-items-center rounded-lg bg-accent/15 text-accent-soft">
          <ChatIcon />
        </div>
        <div className="min-w-0">
          <h1 className="truncate text-sm font-semibold">Chatbot</h1>
          <p className="truncate text-[11px] text-ink-faint">
            trimming vs summarizing
          </p>
        </div>
      </div>

      <div className="px-3 pb-3">
        <button
          onClick={onCreate}
          className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-accent px-3 py-2 text-sm font-medium text-white shadow-lg shadow-accent/20 transition hover:bg-accent-soft"
        >
          <PlusIcon />
          New chat
        </button>
      </div>

      <p className="px-4 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-faint">
        Conversations
      </p>

      <nav className="min-h-0 flex-1 overflow-y-auto px-2 pb-2">
        {conversations.length === 0 && (
          <p className="px-2 py-3 text-xs text-ink-faint">Nothing here yet.</p>
        )}

        {conversations.map((conversation) => {
          const active = conversation.id === activeId;
          return (
            <div
              key={conversation.id}
              className={`group relative mb-0.5 flex items-center rounded-lg transition ${
                active ? "bg-white/[0.06]" : "hover:bg-white/[0.03]"
              }`}
            >
              {/* Accent bar instead of a filled row: marks the active thread
                  without competing with the user's own message bubbles. */}
              {active && (
                <span className="absolute left-0 top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-r-full bg-accent" />
              )}

              <button
                onClick={() => onSelect(conversation.id)}
                className="min-w-0 flex-1 px-3 py-2 text-left"
                title={conversation.preview}
              >
                <span
                  className={`block truncate text-[13px] ${
                    active ? "text-ink" : "text-ink-dim"
                  }`}
                >
                  {conversation.preview || `Conversation ${conversation.id}`}
                </span>
                <span className="text-[11px] text-ink-faint">
                  #{conversation.id} · {conversation.message_count} messages
                </span>
              </button>

              <button
                onClick={() => onDelete(conversation.id)}
                aria-label={`Delete conversation ${conversation.id}`}
                className="mr-1.5 grid size-6 shrink-0 place-items-center rounded-md text-ink-faint opacity-0 transition hover:bg-red-500/10 hover:text-red-400 focus:opacity-100 group-hover:opacity-100"
              >
                <TrashIcon />
              </button>
            </div>
          );
        })}
      </nav>
    </div>
  );
}

/* Inline SVGs rather than an icon package: six icons do not justify a
   dependency, and these ship as nothing extra. */

function ChatIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="size-4" stroke="currentColor" strokeWidth="2">
      <path d="M21 12a8 8 0 0 1-8 8H7l-4 3V12a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8Z" strokeLinejoin="round" />
    </svg>
  );
}

function PlusIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="size-4" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

function TrashIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="size-3.5" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M4 7h16M10 11v6M14 11v6M5 7l1 13h12l1-13M9 7V4h6v3" />
    </svg>
  );
}
