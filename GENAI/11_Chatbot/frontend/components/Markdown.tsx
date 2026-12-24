"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import rehypeHighlight from "rehype-highlight";
import remarkGfm from "remark-gfm";

/**
 * Renders an assistant answer.
 *
 * The model is told to reply in Markdown, so showing it raw means readers see
 * literal `**bold**` and ``` fences. remark-gfm adds the things it actually
 * uses beyond basic Markdown -- tables, strikethrough, task lists --
 * and rehype-highlight tags code tokens for the colours in globals.css.
 */
export function Markdown({ content }: { content: string }) {
  return (
    <div className="prose-chat">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeHighlight]}
        components={{
          pre: CodeBlock,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}

/**
 * A fenced code block, with its language and a copy button.
 *
 * Replacing `pre` rather than `code`: the language class and the highlighted
 * spans live on the inner `code` element, which must be passed through
 * untouched, so the chrome has to wrap it from outside.
 */
function CodeBlock({ children }: { children?: React.ReactNode }) {
  const [copied, setCopied] = useState(false);

  // react-markdown hands us <code class="language-python">…</code> as the only
  // child; dig the language and raw text out of its props.
  const code = children as
    | { props?: { className?: string; children?: React.ReactNode } }
    | undefined;

  const language =
    code?.props?.className?.match(/language-(\w+)/)?.[1] ?? "code";

  const copy = async () => {
    const text = extractText(code?.props?.children);
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1400);
    } catch {
      // clipboard is blocked outside a secure context; the button simply does
      // nothing rather than throwing into the render tree
    }
  };

  return (
    <div className="group/code my-3 overflow-hidden rounded-xl border border-line bg-black/40">
      <div className="flex items-center justify-between border-b border-line-soft bg-white/[0.02] px-3 py-1.5">
        <span className="font-mono text-[11px] uppercase tracking-wider text-ink-faint">
          {language}
        </span>
        <button
          onClick={copy}
          className="rounded px-1.5 py-0.5 text-[11px] text-ink-faint transition hover:bg-white/5 hover:text-ink-dim"
        >
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="px-3.5 py-3">{children}</pre>
    </div>
  );
}

/** Flatten the highlighted span tree back into plain text for the clipboard. */
function extractText(node: React.ReactNode): string {
  if (node === null || node === undefined || typeof node === "boolean") return "";
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(extractText).join("");

  const element = node as { props?: { children?: React.ReactNode } };
  return element.props ? extractText(element.props.children) : "";
}
