"use client";

import React, { useState } from "react";
import type { MatchupTrendCategory } from "@/lib/matchups/matchup-hubs-types";

export interface MatchupTrendsAccordionProps {
  readonly categories: readonly MatchupTrendCategory[];
}

export function MatchupTrendsAccordion({
  categories,
}: MatchupTrendsAccordionProps): JSX.Element {
  const [openCategories, setOpenCategories] = useState<Record<string, boolean>>(() => {
    const initial: Record<string, boolean> = {};
    for (const cat of categories) {
      initial[cat.category] = true;
    }
    return initial;
  });

  const toggle = (name: string): void => {
    setOpenCategories((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  return (
    <section
      id="trends"
      aria-labelledby="betting-trends-heading"
      className="rounded-xl border border-mineral bg-eclipse p-6 space-y-5 scroll-mt-24"
    >
      <div className="border-b border-mineral pb-4">
        <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
          Historical Market Patterns
        </p>
        <h2
          id="betting-trends-heading"
          className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white"
        >
          Historical Betting Trends
        </h2>
        <p className="mt-1 text-xs text-ion-2">
          Verified team and head-to-head splits meeting a three-quarters (3-in-4) or higher
          historical frequency across recorded NFL schedules. Past patterns do not guarantee
          future outcomes.
        </p>
      </div>

      <div className="space-y-3">
        {categories.map((cat) => {
          const isOpen = Boolean(openCategories[cat.category]);
          return (
            <div
              key={cat.category}
              className="rounded-lg border border-mineral bg-carbon/70 overflow-hidden"
            >
              <button
                type="button"
                onClick={() => toggle(cat.category)}
                aria-expanded={isOpen}
                className="flex w-full items-center justify-between px-4 py-3 text-left transition-colors hover:bg-eclipse/60"
              >
                <span className="font-display text-lg uppercase tracking-tight text-ion-white">
                  {cat.category}
                </span>
                <span className="font-mono text-xs text-ion-2">
                  {cat.items.length} trend{cat.items.length === 1 ? "" : "s"}{" "}
                  {isOpen ? "[-]" : "[+]"}
                </span>
              </button>

              {isOpen ? (
                <div className="border-t border-mineral px-4 py-3 space-y-2.5">
                  {cat.items.length === 0 ? (
                    <p className="font-mono text-xs text-ion-2">
                      No historical splits met the three-quarters frequency threshold in this
                      category.
                    </p>
                  ) : (
                    cat.items.map((item, idx) => (
                      <div
                        key={`${cat.category}-${idx}`}
                        className="flex flex-wrap items-center justify-between gap-2 rounded border border-mineral/70 bg-eclipse/60 px-3 py-2.5"
                      >
                        <div className="flex items-center gap-2">
                          {item.isHot ? (
                            <span className="rounded border border-caution/60 bg-caution/15 px-1.5 py-0.5 font-mono text-[10px] font-bold uppercase text-caution">
                              Hot
                            </span>
                          ) : null}
                          <span className="text-sm text-ion-1">{item.text}</span>
                        </div>
                        <div className="flex items-center gap-3 font-mono text-xs tabular-nums">
                          <span className="text-verify font-semibold">
                            {item.ratePct.toFixed(1)}%
                          </span>
                          <span className="text-ion-2">
                            ({item.hits}/{item.sample})
                          </span>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </section>
  );
}
