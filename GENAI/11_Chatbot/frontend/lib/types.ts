/**
 * The shapes the API deals in.
 *
 * Mirrors app/schemas/chat.py on the backend by hand. If that file changes and
 * this one does not, TypeScript cannot save you -- the compiler trusts these
 * declarations and the data arrives as untyped JSON at runtime. The
 * alternative is generating these from the OpenAPI schema at /openapi.json,
 * which is worth doing once the API stops moving.
 */

/** How the backend makes a long chat fit in the token budget. */
export type Strategy = "summary" | "trim";

export interface Message {
  id: number;
  role: "user" | "assistant";
  content: string;
  created_at?: string | null;
  /** Set on the optimistic bubble shown before the server has replied. */
  pending?: boolean;
}

export interface Conversation {
  id: number;
  message_count: number;
  preview: string;
  updated_at?: string | null;
}

export interface SummaryInfo {
  conversation_id: number;
  summary: string | null;
  last_message_id: number;
  tokens: number;
  detail?: string | null;
}

export interface ChatRequest {
  conversation_id: number;
  message: string;
  strategy: Strategy;
  max_tokens: number;
}

/** User-tunable knobs, held in the UI rather than on the server. */
export interface ChatSettings {
  strategy: Strategy;
  maxTokens: number;
  streaming: boolean;
}
