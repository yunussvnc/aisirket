"use client";

import { useState, type FormEvent } from "react";
import { Send } from "lucide-react";
import type { ChatPreset } from "@/content/demos/types";

interface ScenarioPickerProps {
  presets: ChatPreset[];
  usedPresetIds?: string[];
  locale: "tr" | "en";
  placeholder: string;
  sendLabel: string;
  presetsLabel: string;
  disabled?: boolean;
  onSelectPreset: (preset: ChatPreset) => void;
  onSendFreeText: (text: string) => void;
}

export function ScenarioPicker({
  presets,
  usedPresetIds = [],
  locale,
  placeholder,
  sendLabel,
  presetsLabel,
  disabled = false,
  onSelectPreset,
  onSendFreeText,
}: ScenarioPickerProps) {
  const [text, setText] = useState("");

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const cleaned = text.trim();
    if (!cleaned || disabled) return;
    setText("");
    onSendFreeText(cleaned);
  }

  return (
    <div className="border-t border-white/10 bg-[#14100e] px-4 py-3.5 sm:px-5">
      {presets.length > 0 && (
        <div className="mb-3">
          <p className="mb-2 font-mono text-[10px] tracking-[0.14em] text-[var(--ink-faint)] uppercase">
            {presetsLabel}
          </p>
          <div className="flex flex-wrap gap-2">
            {presets.map((preset) => {
              const used = usedPresetIds.includes(preset.id);
              return (
                <button
                  key={preset.id}
                  type="button"
                  disabled={disabled}
                  onClick={() => onSelectPreset(preset)}
                  className={`min-h-9 rounded-full border px-3.5 py-1.5 text-left text-xs font-medium transition-colors hover:border-[var(--accent)]/60 hover:bg-[var(--accent)]/10 disabled:opacity-50 ${
                    used
                      ? "border-white/10 bg-transparent text-[var(--ink-faint)]"
                      : "border-[var(--accent)]/40 bg-white/[0.04] text-[var(--ink)]"
                  }`}
                >
                  {used ? "✓ " : ""}
                  {preset.label[locale]}
                </button>
              );
            })}
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex items-center gap-2">
        <label htmlFor="demo-chat-input" className="sr-only">
          {placeholder}
        </label>
        <input
          id="demo-chat-input"
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          maxLength={240}
          readOnly={disabled}
          aria-busy={disabled}
          placeholder={placeholder}
          className="min-h-11 flex-1 rounded-xl border border-white/15 bg-[#0e0b09] px-3.5 py-2 text-sm text-[var(--ink)] placeholder:text-[var(--ink-faint)] focus:border-[var(--accent)] focus:outline-none read-only:opacity-60"
        />
        <button
          type="submit"
          disabled={disabled || !text.trim()}
          aria-label={sendLabel}
          className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-full bg-[var(--ink)] px-4 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white disabled:opacity-45"
        >
          <Send className="h-4 w-4" aria-hidden="true" />
        </button>
      </form>
    </div>
  );
}
