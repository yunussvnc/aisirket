"use client";

import { useState } from "react";
import { ChevronDown } from "lucide-react";
import { useLanguage } from "@/i18n/language-context";

interface FaqEntry {
  q: string;
  a: string;
}

/** `items` verilmezse sözlükteki ana sayfa SSS'i gösterilir. */
export function FaqAccordion({ items }: { items?: FaqEntry[] }) {
  const { t } = useLanguage();
  const [openIdx, setOpenIdx] = useState<number | null>(0);
  const list = items ?? t.faq.items;

  return (
    <div className="divide-y divide-white/10 rounded-2xl border border-white/10 bg-[#15110f]/60 backdrop-blur-md">
      {list.map((item, idx) => {
        const isOpen = openIdx === idx;
        return (
          <div key={item.q}>
            <h2 className="m-0 text-base">
              <button
                type="button"
                onClick={() => setOpenIdx(isOpen ? null : idx)}
                aria-expanded={isOpen}
                aria-controls={`faq-panel-${idx}`}
                id={`faq-head-${idx}`}
                className="flex w-full items-center justify-between gap-4 px-6 py-5 text-left text-base font-semibold text-slate-100 transition-colors hover:text-teal-200"
              >
                <span>{item.q}</span>
                <ChevronDown
                  className={`h-5 w-5 shrink-0 text-slate-400 transition-transform duration-200 ${
                    isOpen ? "rotate-180 text-teal-300" : ""
                  }`}
                  aria-hidden="true"
                />
              </button>
            </h2>
            {isOpen && (
              <div
                id={`faq-panel-${idx}`}
                role="region"
                aria-labelledby={`faq-head-${idx}`}
                className="px-6 pb-5 text-sm leading-relaxed text-slate-300">
                {item.a}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
