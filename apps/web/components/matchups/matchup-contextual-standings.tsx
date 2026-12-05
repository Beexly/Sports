import React from "react";
import type { MatchupStandingsSlice } from "@/lib/matchups/matchup-hubs-types";

export interface MatchupContextualStandingsProps {
  readonly slices: readonly MatchupStandingsSlice[];
}

export function MatchupContextualStandings({
  slices,
}: MatchupContextualStandingsProps): JSX.Element {
  return (
    <section
      id="standings"
      aria-labelledby="contextual-standings-heading"
      className="rounded-xl border border-mineral bg-eclipse p-6 space-y-5 scroll-mt-24"
    >
      <div className="border-b border-mineral pb-4">
        <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
          Conference Neighborhood (+/- 1 Rank)
        </p>
        <h2
          id="contextual-standings-heading"
          className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white"
        >
          Contextual Standings
        </h2>
      </div>

      {slices.length === 0 ? (
        <p className="font-mono text-xs text-ion-2">
          Conference standings snapshot unavailable.
        </p>
      ) : (
        <div className="space-y-6">
          {slices.map((slice) => {
            const hasTies = slice.rows.some((r) => r.t > 0);
            return (
              <div key={slice.conference} className="space-y-2">
                <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-ion-2">
                  {slice.conference} Standings Slice
                </h3>
                <div className="overflow-x-auto rounded-lg border border-mineral bg-carbon/60">
                  <table className="w-full text-left font-mono text-xs">
                    <thead className="border-b border-mineral bg-eclipse text-[10px] uppercase tracking-[0.14em] text-ion-2">
                      <tr>
                        <th scope="col" className="px-3 py-2.5">Rk</th>
                        <th scope="col" className="px-3 py-2.5">Team</th>
                        <th scope="col" className="px-3 py-2.5 text-right">GP</th>
                        <th scope="col" className="px-3 py-2.5 text-right">W</th>
                        <th scope="col" className="px-3 py-2.5 text-right">L</th>
                        {hasTies ? (
                          <th scope="col" className="px-3 py-2.5 text-right">T</th>
                        ) : null}
                        <th scope="col" className="px-3 py-2.5 text-right">PF</th>
                        <th scope="col" className="px-3 py-2.5 text-right">PA</th>
                        <th scope="col" className="px-3 py-2.5 text-right">PF-PA</th>
                        <th scope="col" className="px-3 py-2.5 text-right">L5 Form</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-mineral/50">
                      {slice.rows.map((row) => (
                        <tr
                          key={`${slice.conference}-${row.team}`}
                          className={
                            row.isMatchupTeam
                              ? "bg-plasma/15 text-ion-white font-semibold"
                              : "text-ion-1"
                          }
                        >
                          <td className="px-3 py-2.5 tabular-nums">{row.rank}</td>
                          <td className="px-3 py-2.5 whitespace-nowrap">
                            {row.teamName} ({row.team})
                          </td>
                          <td className="px-3 py-2.5 text-right tabular-nums">{row.gp}</td>
                          <td className="px-3 py-2.5 text-right tabular-nums">{row.w}</td>
                          <td className="px-3 py-2.5 text-right tabular-nums">{row.l}</td>
                          {hasTies ? (
                            <td className="px-3 py-2.5 text-right tabular-nums">{row.t}</td>
                          ) : null}
                          <td className="px-3 py-2.5 text-right tabular-nums">{row.pf}</td>
                          <td className="px-3 py-2.5 text-right tabular-nums">{row.pa}</td>
                          <td className="px-3 py-2.5 text-right tabular-nums">
                            {row.diff > 0 ? `+${row.diff}` : row.diff}
                          </td>
                          <td className="px-3 py-2.5">
                            <div className="flex items-center justify-end gap-1">
                              {row.formDots.map((dot, idx) => (
                                <span
                                  key={`${row.team}-dot-${idx}`}
                                  title={dot}
                                  className={`inline-flex h-5 w-5 items-center justify-center rounded-full border text-[10px] font-bold ${
                                    dot === "W"
                                      ? "border-verify/50 bg-verify/15 text-verify"
                                      : dot === "L"
                                        ? "border-mineral bg-eclipse text-ion-2"
                                        : "border-caution/50 bg-caution/15 text-caution"
                                  }`}
                                >
                                  {dot}
                                </span>
                              ))}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
