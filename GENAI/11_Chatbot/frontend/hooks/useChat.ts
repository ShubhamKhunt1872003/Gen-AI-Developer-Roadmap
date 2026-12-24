"use client";

/**
 * All chat state and the actions that change it.
 *
 * Components below this are presentational: they take props and raise events.
 * Keeping the orchestration in one hook is what stops "which component owns the
 * message list?" from becoming a question, and it means the whole flow can be
 * read top to bottom in one file.
 */

import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, api } from "@/lib/api";
import { streamChat } from "@/lib/stream";
import type {
  ChatSettings,
  Conversation,
  Message,
  SummaryInfo,
} from "@/lib/types";

const DEFAULT_SETTINGS: ChatSettings = {
  strategy: "summary",
  maxTokens: 2000,
  streaming: true,
};

export function useChat() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [summary, setSummary] = useState<SummaryInfo | null>(null);
  const [settings, setSettings] = useState<ChatSettings>(DEFAULT_SETTINGS);
  const [streamingText, setStreamingText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Lets a send in flight be cancelled, either by the user or by switching
  // conversation mid-answer.
  const abortRef = useRef<AbortController | null>(null);

  const describe = (caught: unknown) =>
    caught instanceof ApiError ? caught.message : String(caught);

  /* ----------------------------------------------------------------- load */

  const refreshConversations = useCallback(async () => {
    try {
      setConversations(await api.listConversations());
    } catch (caught) {
      setError(describe(caught));
    }
  }, []);

  const openConversation = useCallback(async (id: number) => {
    abortRef.current?.abort();
    setConversationId(id);
    setStreamingText("");
    setError(null);

    try {
      // Both at once: they are independent, and serial awaits would show the
      // messages a beat before the memory panel catches up.
      const [history, summaryInfo] = await Promise.all([
        api.getHistory(id),
        api.getSummary(id),
      ]);
      setMessages(history);
      setSummary(summaryInfo);
    } catch (caught) {
      setError(describe(caught));
    }
  }, []);

  const newConversation = useCallback(async () => {
    try {
      const created = await api.createConversation();
      setConversationId(created.id);
      setMessages([]);
      setSummary(null);
      setError(null);
      // Deliberately not added to the sidebar yet: a conversation exists once
      // it has a message, and the backend agrees -- the row appears on first
      // send. Listing it now would leave a ghost if the user never types.
    } catch (caught) {
      setError(describe(caught));
    }
  }, []);

  const removeConversation = useCallback(
    async (id: number) => {
      try {
        await api.deleteConversation(id);
        await refreshConversations();
        if (id === conversationId) {
          setConversationId(null);
          setMessages([]);
          setSummary(null);
        }
      } catch (caught) {
        setError(describe(caught));
      }
    },
    [conversationId, refreshConversations],
  );

  /* ----------------------------------------------------------------- send */

  const send = useCallback(
    async (text: string) => {
      if (!conversationId || !text.trim() || sending) return;

      const body = {
        conversation_id: conversationId,
        message: text,
        strategy: settings.strategy,
        max_tokens: settings.maxTokens,
      };

      // Optimistic bubble, so the message appears the instant it is sent.
      // Negative id: the server has not assigned a real one yet, and a negative
      // number can never collide with one it will.
      const optimistic: Message = {
        id: -Date.now(),
        role: "user",
        content: text,
        pending: true,
      };

      setMessages((current) => [...current, optimistic]);
      setSending(true);
      setStreamingText("");
      setError(null);

      const finish = async () => {
        // Refetched rather than patched together locally: the server owns the
        // ids and timestamps, and it saves a partial answer if the stream was
        // cut, so its copy is the truthful one.
        try {
          const [history, summaryInfo] = await Promise.all([
            api.getHistory(conversationId),
            api.getSummary(conversationId),
          ]);
          setMessages(history);
          setSummary(summaryInfo);
        } catch (caught) {
          setError(describe(caught));
        }
        setStreamingText("");
        setSending(false);
        void refreshConversations();
      };

      if (!settings.streaming) {
        try {
          await api.send(body);
        } catch (caught) {
          setError(describe(caught));
        }
        await finish();
        return;
      }

      const controller = new AbortController();
      abortRef.current = controller;

      await streamChat(
        body,
        {
          onDelta: (delta) => setStreamingText((current) => current + delta),
          // Replace, never append: the done event carries the full answer, and
          // appending it to the deltas renders the reply twice.
          onDone: (full) => setStreamingText(full),
          onError: (message) => setError(message),
        },
        controller.signal,
      );

      abortRef.current = null;
      await finish();
    },
    [conversationId, sending, settings, refreshConversations],
  );

  const stop = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
  }, []);

  /* ----------------------------------------------------------------- init */

  useEffect(() => {
    // Open the most recent conversation on first load, or start a fresh one if
    // the database is empty, so the user never lands on a dead screen.
    let cancelled = false;

    (async () => {
      try {
        const existing = await api.listConversations();
        if (cancelled) return;
        setConversations(existing);

        if (existing.length > 0) await openConversation(existing[0].id);
        else await newConversation();
      } catch (caught) {
        if (!cancelled) setError(describe(caught));
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [openConversation, newConversation]);

  return {
    conversations,
    conversationId,
    messages,
    summary,
    settings,
    streamingText,
    sending,
    error,
    setSettings,
    send,
    stop,
    openConversation,
    newConversation,
    removeConversation,
    dismissError: () => setError(null),
  };
}
