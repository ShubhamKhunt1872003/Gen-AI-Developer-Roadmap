"use client";

import type { ChatSettings, Strategy } from "@/lib/types";

interface Props {
  settings: ChatSettings;
  onChange: (settings: ChatSettings) => void;
}

const STRATEGIES: { value: Strategy; label: string; hint: string }[] = [
  {
    value: "summary",
    label: "Summary",
    hint: "Old turns are folded into running notes, so nothing is truly lost. Costs one extra model call when the budget overflows.",
  },
  {
    value: "trim",
    label: "Trim",
    hint: "Old turns are dropped outright. Free and instant, but the bot genuinely forgets them.",
  },
];

export function SettingsPanel({ settings, onChange }: Props) {
  const current = STRATEGIES.find((s) => s.value === settings.strategy)!;

  return (
    <div className="border-t border-line-soft px-4 py-3.5">
      <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-ink-faint">
        Memory strategy
      </p>

      {/* Segmented control. The sliding pill is one absolutely positioned
          element moved with a transform, so switching animates instead of
          snapping between two backgrounds. */}
      <div className="relative mb-2.5 flex rounded-lg bg-black/40 p-1">
        <span
          className="absolute inset-y-1 w-[calc(50%-0.25rem)] rounded-md bg-accent shadow-md shadow-accent/20 transition-transform duration-200"
          style={{
            transform:
              settings.strategy === "summary"
                ? "translateX(0)"
                : "translateX(100%)",
          }}
        />
        {STRATEGIES.map((strategy) => (
          <button
            key={strategy.value}
            onClick={() => onChange({ ...settings, strategy: strategy.value })}
            className={`relative z-10 flex-1 rounded-md py-1.5 text-xs font-medium transition ${
              settings.strategy === strategy.value
                ? "text-white"
                : "text-ink-faint hover:text-ink-dim"
            }`}
          >
            {strategy.label}
          </button>
        ))}
      </div>

      <p className="mb-3.5 text-[11px] leading-relaxed text-ink-faint">
        {current.hint}
      </p>

      <div className="mb-1.5 flex items-baseline justify-between">
        <label htmlFor="budget" className="text-[11px] font-semibold uppercase tracking-wider text-ink-faint">
          History budget
        </label>
        <span className="font-mono text-xs text-ink-dim">
          {settings.maxTokens.toLocaleString()}
          <span className="text-ink-faint"> tok</span>
        </span>
      </div>

      <input
        id="budget"
        type="range"
        min={20}
        max={4000}
        step={20}
        value={settings.maxTokens}
        onChange={(event) =>
          onChange({ ...settings, maxTokens: Number(event.target.value) })
        }
        className="h-1 w-full cursor-pointer appearance-none rounded-full bg-line accent-accent"
      />

      <p className="mt-1.5 text-[11px] leading-relaxed text-ink-faint">
        Drop it to 20 and send a few turns to watch the memory work.
      </p>

      <label className="mt-3.5 flex cursor-pointer items-center justify-between text-xs text-ink-dim">
        Stream the answer
        <input
          type="checkbox"
          checked={settings.streaming}
          onChange={(event) =>
            onChange({ ...settings, streaming: event.target.checked })
          }
          className="size-3.5 cursor-pointer accent-accent"
        />
      </label>
    </div>
  );
}
