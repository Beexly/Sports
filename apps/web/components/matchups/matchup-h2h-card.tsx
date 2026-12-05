import React from "react";
import type { MatchupH2H } from "@/lib/matchups/matchup-hubs-types";

export interface MatchupH2HCardProps {
  readonly h2h: MatchupH2H;
  readonly awayName: string;
  readonly homeName: string;
  readonly awayColor?: string;
  readonly homeColor?: string;
}

export function MatchupH2HCard({
  h2h,
  awayName,
  homeName,
  awayColor = "#38bdf8",
  homeColor = "#34d399",
}: MatchupH2HCardProps): JSX.Element {
  const total = Math.max(h2h.totalMeetings, 1);
  const awayWidth = (h2h.awayWins / total) * 100;
  const tieWidth = h2h.ties > 0 ? (h2h.ties / total) * 100 : 0;
  const homeWidth = Math.max(0, 100 - awayWidth - tieWidth);

  return (
    <section
      id="h2h"
      aria-labelledby="h2h-heading"
      className="rounded-xl border border-mineral bg-eclipse p-6 space-y-5 scroll-mt-24"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-4">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
            Series History (1999-2026)
          </p>
          <h2
            id="h2h-heading"
            className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white"
          >
            Head-to-Head Matchup History
          </h2>
        </div>
        <span className="font-mono text-xs text-ion-2">
          {h2h.totalMeetings} Meetings Recorded
        </span>
      </div>

      {h2h.latestMeeting ? (
        <div className="rounded-lg border border-mineral bg-carbon/80 p-4">
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-plasma">
            Latest Meeting
          </p>
          <p className="mt-1 text-sm text-ion-white">{h2h.latestMeeting.summary}</p>
        </div>
      ) : null}

      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-xs">
          <span className="font-semibold text-ion-white">
            {awayName}: {h2h.awayWins} wins ({h2h.awayWinSharePct.toFixed(1)}%)
          </span>
          {h2h.ties > 0 && typeof h2h.tieSharePct === "number" ? (
            <span className="text-ion-2">
              Ties: {h2h.ties} ({h2h.tieSharePct.toFixed(1)}%)
            </span>
          ) : null}
          <span className="font-semibold text-ion-white">
            {homeName}: {h2h.homeWins} wins ({h2h.homeWinSharePct.toFixed(1)}%)
          </span>
        </div>

        {/* Pure inline SVG horizontal win-share bar */}
        <svg
          viewBox="0 0 600 20"
          role="img"
          aria-label={`${h2h.awayTeam} ${h2h.awayWins} wins, ${h2h.homeTeam} ${h2h.homeWins} wins`}
          className="h-5 w-full overflow-hidden rounded border border-mineral bg-carbon"
        >
          <rect x="0" y="0" width={awayWidth * 6} height="20" fill={awayColor} />
          {h2h.ties > 0 ? (
            <rect
              x={awayWidth * 6}
              y="0"
              width={tieWidth * 6}
              height="20"
              fill="#64748b"
            />
          ) : null}
          <rect
            x={(awayWidth + tieWidth) * 6}
            y="0"
            width={homeWidth * 6}
            height="20"
            fill={homeColor}
          />
        </svg>

        <div className="grid gap-3 sm:grid-cols-2 font-mono text-xs">
          <div className="rounded border border-mineral bg-carbon/60 px-3 py-2">
            <span className="text-ion-2">{h2h.awayTeam} at Home vs {h2h.homeTeam}: </span>
            <span className="font-semibold text-ion-white">{h2h.awayTeamAtHomeRecord}</span>
          </div>
          <div className="rounded border border-mineral bg-carbon/60 px-3 py-2">
            <span className="text-ion-2">{h2h.homeTeam} at Home vs {h2h.awayTeam}: </span>
            <span className="font-semibold text-ion-white">{h2h.homeTeamAtHomeRecord}</span>
          </div>
        </div>
      </div>

      {h2h.recentMeetings.length > 0 ? (
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead className="border-b border-mineral text-[10px] uppercase tracking-[0.14em] text-ion-2">
              <tr>
                <th scope="col" className="py-2 pr-3">Season</th>
                <th scope="col" className="py-2 pr-3">Date</th>
                <th scope="col" className="py-2 pr-3">Matchup</th>
                <th scope="col" className="py-2 pr-3">Score</th>
                <th scope="col" className="py-2 text-right">Total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-mineral/50 text-ion-1">
              {h2h.recentMeetings.map((m) => (
                <tr key={m.gameId}>
                  <td className="py-2 pr-3">
                    {m.season} Wk {m.week}
                  </td>
                  <td className="py-2 pr-3 text-ion-2">{m.gameday}</td>
                  <td className="py-2 pr-3 text-ion-white">
                    {m.awayTeam} @ {m.homeTeam}
                  </td>
                  <td className="py-2 pr-3 tabular-nums text-ion-white">
                    {m.awayScore ?? "-"}-{m.homeScore ?? "-"}
                  </td>
                  <td className="py-2 text-right tabular-nums text-ion-2">
                    {m.totalLine !== null ? m.totalLine.toFixed(1) : "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}
