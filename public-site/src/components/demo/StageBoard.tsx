"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, GripVertical } from "lucide-react";
import type {
  BoardCard,
  BoardScenarioConfig,
  LeadCardData,
} from "@/content/demos/types";

interface StageBoardProps {
  config: BoardScenarioConfig;
  locale: "tr" | "en";
  onSelectLead?: (lead: LeadCardData) => void;
}

export function StageBoard({ config, locale, onSelectLead }: StageBoardProps) {
  const [cards, setCards] = useState<BoardCard[]>(config.cards);
  const [selectedCardId, setSelectedCardId] = useState<string>(
    config.cards[0]?.id ?? ""
  );
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const focusMove = useRef<{ cardId: string; dir: -1 | 1 } | null>(null);

  // Moving a card remounts it in the new column; hand keyboard focus back to its move button.
  useEffect(() => {
    const pending = focusMove.current;
    if (!pending) return;
    focusMove.current = null;
    const same = document.querySelector<HTMLButtonElement>(`[data-move="${pending.cardId}:${pending.dir}"]:not(:disabled)`);
    const other = document.querySelector<HTMLButtonElement>(`[data-move^="${pending.cardId}:"]:not(:disabled)`);
    (same ?? other)?.focus();
  }, [cards]);

  function emitLead(card: BoardCard, stageId: string) {
    if (!onSelectLead) return;
    const stage = config.stages.find((s) => s.id === stageId);
    const baseLead: LeadCardData = card.lead ?? {
      title: card.title,
      channel: card.channel,
      fields: [],
    };
    onSelectLead({
      ...baseLead,
      status: stage ? stage.title : baseLead.status,
    });
  }

  function moveCard(cardId: string, targetStageId: string) {
    const targetStage = config.stages.find((s) => s.id === targetStageId);
    const existing = cards.find((c) => c.id === cardId);
    if (!targetStage || !existing) return;
    const updated = { ...existing, stageId: targetStageId };
    setCards((prev) => prev.map((c) => (c.id === cardId ? updated : c)));
    setSelectedCardId(cardId);
    emitLead(updated, targetStageId);
    setAnnouncement(
      locale === "tr"
        ? `${existing.title.tr} kartı "${targetStage.title.tr}" aşamasına taşındı.`
        : `Moved "${existing.title.en}" to "${targetStage.title.en}".`
    );
  }

  function stepCard(card: BoardCard, delta: -1 | 1) {
    const idx = config.stages.findIndex((s) => s.id === card.stageId);
    const next = config.stages[idx + delta];
    if (next) {
      moveCard(card.id, next.id);
      focusMove.current = { cardId: card.id, dir: delta };
    }
  }

  return (
    <div className="editorial-panel rounded-2xl p-4 sm:p-5">
      <p className="sr-only" role="status" aria-live="polite">
        {announcement}
      </p>

      <div className="grid gap-3.5 sm:grid-cols-2">
        {config.stages.map((stage, stageIdx) => {
          const stageCards = cards.filter((c) => c.stageId === stage.id);
          return (
            <section
              key={stage.id}
              aria-label={stage.title[locale]}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const id = e.dataTransfer.getData("text/plain") || draggedId;
                if (id) moveCard(id, stage.id);
                setDraggedId(null);
              }}
              className="flex min-h-[168px] flex-col rounded-xl border border-white/10 bg-[#100d0b]/85 p-3"
            >
              <header className="mb-3 flex items-center justify-between border-b border-white/10 pb-2">
                <h3 className="font-mono text-[11px] font-semibold tracking-[0.12em] text-[var(--ink)] uppercase">
                  {stage.title[locale]}
                </h3>
                <span className="rounded-full bg-white/[0.06] px-2 py-0.5 font-mono text-[10px] text-[var(--ink-faint)] tabular-nums">
                  {stageCards.length}
                </span>
              </header>

              <div className="flex flex-1 flex-col gap-2.5">
                {stageCards.map((card) => {
                  const isSelected = card.id === selectedCardId;
                  const canLeft = stageIdx > 0;
                  const canRight = stageIdx < config.stages.length - 1;
                  return (
                    <article
                      key={card.id}
                      draggable
                      onDragStart={(e) => {
                        setDraggedId(card.id);
                        e.dataTransfer.setData("text/plain", card.id);
                      }}
                      onDragEnd={() => setDraggedId(null)}
                      onClick={() => {
                        setSelectedCardId(card.id);
                        emitLead(card, card.stageId);
                      }}
                      className={`rounded-xl border p-3 transition-colors ${
                        isSelected
                          ? "border-[var(--accent)]/55 bg-[#1b1512]"
                          : "border-white/10 bg-[#15110f] hover:border-white/25"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedCardId(card.id);
                            emitLead(card, card.stageId);
                          }}
                          className="min-w-0 flex-1 text-left focus-visible:rounded-md"
                        >
                          <p className="text-xs font-semibold text-[var(--ink)]">
                            {card.title[locale]}
                          </p>
                          <p className="mt-0.5 text-[11px] text-[var(--ink-soft)]">
                            {card.subtitle[locale]}
                          </p>
                        </button>
                        <GripVertical
                          className="h-4 w-4 shrink-0 text-[var(--ink-faint)]"
                          aria-hidden="true"
                        />
                      </div>

                      <div className="mt-2.5 flex items-center justify-between gap-2 border-t border-white/10 pt-2">
                        <span className="font-mono text-[10px] text-[var(--accent)]">
                          {card.channel[locale]}
                        </span>
                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            disabled={!canLeft}
                            data-move={`${card.id}:-1`}
                            onClick={(e) => {
                              e.stopPropagation();
                              stepCard(card, -1);
                            }}
                            aria-label={
                              locale === "tr"
                                ? `${card.title.tr} kartını önceki aşamaya taşı`
                                : `Move ${card.title.en} to previous stage`
                            }
                            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-white/15 bg-white/[0.04] text-[var(--ink)] transition-colors hover:border-[var(--accent)]/60 disabled:opacity-30"
                          >
                            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                          </button>
                          <button
                            type="button"
                            disabled={!canRight}
                            data-move={`${card.id}:1`}
                            onClick={(e) => {
                              e.stopPropagation();
                              stepCard(card, 1);
                            }}
                            aria-label={
                              locale === "tr"
                                ? `${card.title.tr} kartını sonraki aşamaya taşı`
                                : `Move ${card.title.en} to next stage`
                            }
                            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-white/15 bg-white/[0.04] text-[var(--ink)] transition-colors hover:border-[var(--accent)]/60 disabled:opacity-30"
                          >
                            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                          </button>
                        </div>
                      </div>
                    </article>
                  );
                })}
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
