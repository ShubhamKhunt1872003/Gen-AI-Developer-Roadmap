"use client";

import { ChatWindow } from "@/components/ChatWindow";
import { Composer } from "@/components/Composer";
import { MemoryPanel } from "@/components/MemoryPanel";
import { SettingsPanel } from "@/components/SettingsPanel";
import { Sidebar } from "@/components/Sidebar";
import { useChat } from "@/hooks/useChat";

/**
 * The shell. Holds no state of its own -- it wires the hook to the components,
 * and that is deliberately all it does.
 */
export default function ChatPage() {
  const chat = useChat();

  return (
    <main className="flex h-screen">
      <aside className="flex w-[17rem] shrink-0 flex-col border-r border-line-soft bg-surface/60 backdrop-blur">
        <Sidebar
          conversations={chat.conversations}
          activeId={chat.conversationId}
          onSelect={chat.openConversation}
          onCreate={chat.newConversation}
          onDelete={chat.removeConversation}
        />
        {/* Capped and scrollable: on a short window the conversation list
            gives up space first, but the settings must never be clipped off
            the bottom of the screen. */}
        <div className="max-h-[52%] shrink-0 overflow-y-auto">
          <SettingsPanel settings={chat.settings} onChange={chat.setSettings} />
        </div>
      </aside>

      <section className="flex min-w-0 flex-1 flex-col">
        <header className="flex shrink-0 items-center justify-between border-b border-line-soft px-5 py-3">
          <div className="min-w-0">
            <h2 className="truncate text-sm font-semibold">
              {chat.conversationId
                ? `Conversation #${chat.conversationId}`
                : "Chatbot"}
            </h2>
            <p className="truncate text-[11px] text-ink-faint">
              {chat.settings.strategy === "summary"
                ? "Summarizing memory"
                : "Trimming memory"}
              {" · "}
              {chat.settings.maxTokens.toLocaleString()} token budget
              {chat.settings.streaming ? " · streaming" : ""}
            </p>
          </div>

          <span
            className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] transition ${
              chat.sending
                ? "border-accent/40 bg-accent/10 text-accent-soft"
                : "border-line text-ink-faint"
            }`}
          >
            <span
              className={`size-1.5 rounded-full ${
                chat.sending ? "animate-pulse bg-accent-soft" : "bg-emerald-500"
              }`}
            />
            {chat.sending ? "Thinking" : "Ready"}
          </span>
        </header>

        {chat.error && (
          <div className="flex shrink-0 items-start justify-between gap-3 border-b border-red-500/20 bg-red-500/10 px-5 py-2.5">
            <p className="text-xs text-red-300">{chat.error}</p>
            <button
              onClick={chat.dismissError}
              aria-label="Dismiss error"
              className="shrink-0 text-xs text-red-400/70 transition hover:text-red-300"
            >
              Dismiss
            </button>
          </div>
        )}

        <ChatWindow
          messages={chat.messages}
          streamingText={chat.streamingText}
          sending={chat.sending}
          onPrompt={chat.send}
        />

        <MemoryPanel
          summary={chat.summary}
          messageCount={chat.messages.length}
        />

        <Composer
          disabled={!chat.conversationId}
          sending={chat.sending}
          onSend={chat.send}
          onStop={chat.stop}
        />
      </section>
    </main>
  );
}
