/**
 * Every call to the backend, in one place.
 *
 * Returns data and touches no DOM, so a component never holds a URL and the
 * endpoints can move without a component noticing.
 *
 * Paths are relative: next.config.ts rewrites /api/* to the FastAPI server, so
 * the browser only ever talks to its own origin. That keeps CORS out of the
 * picture in development and means production is a matter of pointing the
 * rewrite somewhere else, not rebuilding with a new base URL.
 */

import type {
  ChatRequest,
  Conversation,
  Message,
  SummaryInfo,
} from "@/lib/types";

/** Thrown for any non-2xx, carrying the status so callers can branch on it. */
export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...init,
    });
  } catch {
    // fetch only rejects for network-level failures, which in practice means
    // one thing while developing: uvicorn is not running.
    throw new ApiError("Cannot reach the API. Is the backend running?", 0);
  }

  if (!response.ok) {
    throw new ApiError(await describeError(response), response.status);
  }

  return response.json() as Promise<T>;
}

/**
 * Turn an error response into one readable line.
 *
 * FastAPI reports validation failures as a list of per-field objects under
 * `detail`; printing that raw gives the user `[object Object]`.
 */
export async function describeError(response: Response): Promise<string> {
  try {
    const body = await response.json();
    const detail = body?.detail;

    if (typeof detail === "string") return detail;

    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          const field = Array.isArray(item.loc) ? item.loc.at(-1) : "request";
          return `${field}: ${item.msg}`;
        })
        .join("; ");
    }
  } catch {
    // not JSON; fall through to the status line
  }

  return `${response.status} ${response.statusText}`;
}

export const api = {
  listConversations: () => request<Conversation[]>("/api/conversations"),

  createConversation: () =>
    request<Conversation>("/api/conversations", { method: "POST" }),

  deleteConversation: (id: number) =>
    request<{ deleted_messages: number }>(`/api/conversations/${id}`, {
      method: "DELETE",
    }),

  getHistory: (id: number) => request<Message[]>(`/api/chat/${id}`),

  getSummary: (id: number) => request<SummaryInfo>(`/api/chat/${id}/summary`),

  /** Blocking send: resolves once the whole answer is written. */
  send: (body: ChatRequest) =>
    request<Message>("/api/chat", {
      method: "POST",
      body: JSON.stringify(body),
    }),
};
