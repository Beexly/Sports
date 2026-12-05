import React from "react";
import type { MatchupEditorialBlocks as MatchupEditorialData } from "@/lib/matchups/matchup-hubs-types";

export interface MatchupEditorialBlocksProps {
  readonly editorial: MatchupEditorialData;
  readonly awayTeam: string;
  readonly homeTeam: string;
}

export function MatchupEditorialBlocks({
  editorial,
  awayTeam,
  homeTeam,
}: MatchupEditorialBlocksProps): JSX.Element {
  const { matchupPreview, awayOverview, homeOverview, featuredEdge } = editorial;

  return (
    <section
      id="prediction"
      aria-labelledby="matchup-breakdown-heading"
      className="space-y-6 scroll-mt-24"
    >
      <div className="rounded-xl border border-mineral bg-eclipse p-6">
        <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
          Matchup Breakdown
        </p>
        <h2
          id="matchup-breakdown-heading"
          className="mt-2 font-display text-2xl uppercase tracking-tight text-ion-white"
        >
          Matchup Preview
        </h2>
        <p className="mt-3 text-sm leading-relaxed text-ion-1">{matchupPreview}</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {[
          { label: `${awayTeam} Team Overview`, data: awayOverview },
          { label: `${homeTeam} Team Overview`, data: homeOverview },
        ].map(({ label, data }) => (
          <article
            key={data.team}
            className="rounded-xl border border-mineral bg-eclipse/80 p-5 space-y-4"
          >
            <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-3">
              <div>
                <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-plasma">
                  {label}
                </p>
                <h3 className="mt-1 font-display text-xl uppercase tracking-tight text-ion-white">
                  {data.teamName}
                </h3>
              </div>
              <span className="rounded border border-mineral bg-carbon px-2.5 py-1 font-mono text-[11px] text-ion-1">
                QB1: {data.qb1}
              </span>
            </div>

            <p className="text-sm leading-relaxed text-ion-1">{data.summary}</p>

            <div className="grid grid-cols-3 gap-2 font-mono text-xs">
              <div className="rounded border border-mineral bg-carbon/80 px-3 py-2">
                <div className="text-[10px] uppercase text-ion-2">Overall</div>
                <div className="mt-0.5 font-semibold text-ion-white">{data.splits.overall}</div>
              </div>
              <div className="rounded border border-mineral bg-carbon/80 px-3 py-2">
                <div className="text-[10px] uppercase text-ion-2">Home</div>
                <div className="mt-0.5 font-semibold text-ion-white">{data.splits.home}</div>
              </div>
              <div className="rounded border border-mineral bg-carbon/80 px-3 py-2">
                <div className="text-[10px] uppercase text-ion-2">Away</div>
                <div className="mt-0.5 font-semibold text-ion-white">{data.splits.away}</div>
              </div>
            </div>

            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
                Recent 2026 Results
              </p>
              <ul className="mt-2 divide-y divide-mineral/60 rounded border border-mineral bg-carbon/60">
                {data.recentResults.map((res) => (
                  <li
                    key={`${data.team}-w${res.week}-${res.opponent}`}
                    className="flex items-center justify-between px-3 py-2 font-mono text-xs"
                  >
                    <span className="text-ion-2">
                      Wk {res.week} {res.venue} {res.opponent}
                    </span>
                    <span className="flex items-center gap-2 tabular-nums">
                      <span className="text-ion-white">
                        {res.teamScore}-{res.oppScore}
                      </span>
                      <span
                        className={`inline-flex w-5 justify-center rounded border py-0.5 text-[10px] font-bold ${
                          res.result === "W"
                            ? "border-verify/50 bg-verify/15 text-verify"
                            : res.result === "L"
                              ? "border-mineral bg-eclipse text-ion-2"
                              : "border-caution/50 bg-caution/15 text-caution"
                        }`}
                      >
                        {res.result}
                      </span>
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </article>
        ))}
      </div>

      <div
        className="rounded-xl border border-plasma/40 bg-eclipse p-6 space-y-4"
        data-testid="featured-model-edge"
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-mineral pb-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
              {featuredEdge.label} · {featuredEdge.marketType}
            </p>
            <h3 className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white">
              {featuredEdge.selectionCallout}{" "}
              <span className="font-mono text-lg text-verify">({featuredEdge.oddsPrice})</span>
            </h3>
          </div>
          <div className="rounded border border-mineral bg-carbon px-3 py-2 font-mono text-xs text-ion-1">
            Model Projection: {featuredEdge.projectedScore}
          </div>
        </div>

        <div className="space-y-3 text-sm leading-relaxed text-ion-1">
          {featuredEdge.paragraphs.map((para, idx) => (
            <p key={idx}>{para}</p>
          ))}
        </div>
      </div>
    </section>
  );
}
