/**
 * Reading the Server-Sent Event stream from POST /api/chat/stream.
 *
 * Why this is hand-rolled rather than `new EventSource(...)`: EventSource can
 * only issue GET requests and cannot send a body, and this endpoint is a POST
 * carrying JSON. So the stream is read with fetch + a ReadableStream reader,
 * and the SSE framing is parsed here.
 *
 * The framing: events are separated by a blank line, and within one event the
 * `event:` line names the type and the `data:` line carries a JSON payload.
 * Chunks arrive on no particular boundary -- a single read can hold half an
 * event, or three and a bit -- which is what `buffer` is for.
 */

import { describeError } from "@/lib/api";
import type { ChatRequest } from "@/lib/types";

export interface StreamHandlers {
  /** One more piece of text; append it to what is on screen. */
  onDelta: (delta: string) => void;
  /** The finished answer, in full. Replace rather than append -- see below. */
  onDone: (full: string) => void;
  onError: (message: string) => void;
}

interface Frame {
  event: string;
  data: { content?: string; message?: string };
}

function parseFrame(raw: string): Frame | null {
  let event = "message";
  const data: string[] = [];

  for (const line of raw.split("\n")) {
    // \r survives if anything in the chain uses CRLF; strip it before matching
    const clean = line.replace(/\r$/, "");
    if (clean.startsWith("event:")) event = clean.slice(6).trim();
    else if (clean.startsWith("data:")) data.push(clean.slice(5).trim());
  }

  if (data.length === 0) return null;

  try {
    return { event, data: JSON.parse(data.join("\n")) };
  } catch {
    // A frame we cannot parse is not worth killing the stream over.
    return null;
  }
}

export async function streamChat(
  body: ChatRequest,
  handlers: StreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  let response: Response;
  try {
    response = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if ((error as Error).name === "AbortError") return;
    handlers.onError("Cannot reach the API. Is the backend running?");
    return;
  }

  // Validation failures still arrive as ordinary JSON errors: the backend
  // builds the context before the response starts precisely so a bad request
  // is a clean 422 and not an `error` event on a stream already called OK.
  if (!response.ok) {
    handlers.onError(await describeError(response));
    return;
  }

  if (!response.body) {
    handlers.onError("This browser cannot read streaming responses.");
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;

      // `stream: true` so a multi-byte character split across two chunks is
      // held back rather than decoded into a replacement character.
      buffer += decoder.decode(value, { stream: true });

      let boundary = buffer.indexOf("\n\n");
      while (boundary !== -1) {
        const frame = parseFrame(buffer.slice(0, boundary));
        buffer = buffer.slice(boundary + 2);

        if (frame) {
          if (frame.event === "delta" && frame.data.content) {
            handlers.onDelta(frame.data.content);
          } else if (frame.event === "done") {
            // The server sends the complete answer here, so the caller should
            // REPLACE the accumulated text with it rather than append -- append
            // and the whole reply renders twice.
            handlers.onDone(frame.data.content ?? "");
          } else if (frame.event === "error") {
            handlers.onError(frame.data.message ?? "The model call failed.");
          }
        }

        boundary = buffer.indexOf("\n\n");
      }
    }
  } catch (error) {
    if ((error as Error).name !== "AbortError") {
      handlers.onError((error as Error).message);
    }
  } finally {
    // Closing on the way out matters for the aborted case: the backend saves
    // whatever it had generated, so the next history fetch picks up the partial
    // answer instead of losing the turn.
    reader.releaseLock();
  }
}
