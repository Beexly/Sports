"use client";

import { useMemo, useState } from "react";
import { AffiliateOddsButton } from "@/components/affiliate/affiliate-odds-button";
import { ColumnHeaderTooltip } from "@/components/ui/column-header-tooltip";
import { filterUpcomingNflRows, isUpcomingNflMatchup } from "@/lib/nfl-analytics/live-game-filter";
import rawSnapshot from "@/lib/nfl-analytics/td-report-snapshot.json";
import { getPositionBadgeClass } from "@/lib/ui/position-colors";
import type { TdReportSnapshot } from "@/lib/nfl-analytics/types";

const SNAPSHOT = rawSnapshot as TdReportSnapshot;
const UNPRICED_DASH = "—";

type TdMarketKey = "anytime" | "first" | "two_plus";
type PosFilter = "ALL" | "QB" | "RB" | "WR" | "TE";

const DONUT_COLORS = [
  "#FF4D2E",
  "#34D399",
  "#38BDF8",
  "#FBBF24",
  "#A78BFA",
  "#FB7185",
];

function heatCell(val: number, highGood: number, lowGood: number, invert = false): string {
  const ratio = Math.max(0, Math.min(1, (val - lowGood) / Math.max(0.01, highGood - lowGood)));
  const score = invert ? 1 - ratio : ratio;
  if (score >= 0.68) return "bg-verify/15 text-verify";
  if (score <= 0.30) return "bg-alert/15 text-alert";
  return "bg-[#191C23]/60 text-[#EDE8E0]";
}

function formatAmericanOdds(odds: number | null): string {
  if (odds === null || Number.isNaN(odds)) return UNPRICED_DASH;
  return odds > 0 ? `+${odds}` : `${odds}`;
}

function formatPct(p: number | null, digits = 1): string {
  if (p === null || Number.isNaN(p)) return UNPRICED_DASH;
  return `${(p * 100).toFixed(digits)}%`;
}

function DonutShareChart({
  title,
  subtitle,
  slices,
  testId,
}: {
  title: string;
  subtitle: string;
  slices: { label: string; team: string; value: number; display: string }[];
  testId: string;
}) {
  const radius = 58;
  const circumference = 2 * Math.PI * radius;
  const total = slices.reduce((acc, s) => acc + Math.max(0.001, s.value), 0) || 1;
  let offset = 0;

  return (
    <div
      data-testid={testId}
      className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5"
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-[#FF4D2E]">
            {subtitle}
          </p>
          <h3 className="mt-1 font-display text-lg font-semibold text-[#EDE8E0]">{title}</h3>
        </div>
        <span className="rounded border border-[#23262E] bg-[#08090C] px-2 py-0.5 font-mono text-[10px] text-[#8F8A82]">
          Top {slices.length}
        </span>
      </div>

      <div className="mt-4 flex flex-col items-center gap-5 sm:flex-row">
        <svg
          viewBox="0 0 160 160"
          className="h-40 w-40 shrink-0 -rotate-90"
          role="img"
          aria-label={title}
        >
          <circle
            cx="80"
            cy="80"
            r={radius}
            fill="none"
            stroke="#191C23"
            strokeWidth="22"
          />
          {slices.map((s, idx) => {
            const frac = Math.max(0.001, s.value) / total;
            const segLen = frac * circumference;
            const dashArray = `${segLen} ${circumference - segLen}`;
            const dashOffset = -offset;
            offset += segLen;
            return (
              <circle
                key={`${s.label}-${idx}`}
                cx="80"
                cy="80"
                r={radius}
                fill="none"
                stroke={DONUT_COLORS[idx % DONUT_COLORS.length]}
                strokeWidth="22"
                strokeDasharray={dashArray}
                strokeDashoffset={dashOffset}
              />
            );
          })}
          <g className="rotate-90 origin-center">
            <text
              x="80"
              y="76"
              textAnchor="middle"
              fill="#EDE8E0"
              className="font-mono text-[15px] font-bold"
            >
              {slices[0]?.display ?? "0%"}
            </text>
            <text
              x="80"
              y="93"
              textAnchor="middle"
              fill="#8F8A82"
              className="font-mono text-[9px] uppercase"
            >
              Leader
            </text>
          </g>
        </svg>

        <ul className="w-full space-y-2 text-xs">
          {slices.map((s, idx) => (
            <li key={`${s.label}-${idx}`} className="flex items-center justify-between gap-2">
              <span className="flex min-w-0 items-center gap-2">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-full"
                  style={{ backgroundColor: DONUT_COLORS[idx % DONUT_COLORS.length] }}
                />
                <span className="truncate font-medium text-[#EDE8E0]">{s.label}</span>
                <span className="font-mono text-[10px] text-[#8F8A82]">{s.team}</span>
              </span>
              <span className="font-mono font-semibold text-[#C4BFB6]">{s.display}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export function TdBoard({ snapshot = SNAPSHOT }: { snapshot?: TdReportSnapshot }) {
  const [slateFilter, setSlateFilter] = useState<string>("ALL");
  const [posFilter, setPosFilter] = useState<PosFilter>("ALL");
  const [teamFilter, setTeamFilter] = useState<string>("ALL");
  const [market, setMarket] = useState<TdMarketKey>("anytime");
  const [search, setSearch] = useState<string>("");

  const liveRows = useMemo(() => filterUpcomingNflRows(snapshot.rows), [snapshot.rows]);
  const liveTeams = useMemo(
    () => snapshot.teams.filter((t) => isUpcomingNflMatchup(undefined, t)),
    [snapshot.teams],
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return liveRows
      .filter((r) => {
        if (slateFilter !== "ALL" && !r.slates.includes(slateFilter)) return false;
        if (posFilter !== "ALL" && r.pos !== posFilter) return false;
        if (teamFilter !== "ALL" && r.team !== teamFilter) return false;
        if (q && !r.name.toLowerCase().includes(q) && !r.matchup.toLowerCase().includes(q)) {
          return false;
        }
        return true;
      })
      .sort((a, b) => {
        const pa =
          market === "first"
            ? a.firstTdProb
            : market === "two_plus"
              ? a.twoPlusTdProb
              : a.anytimeTdProb;
        const pb =
          market === "first"
            ? b.firstTdProb
            : market === "two_plus"
              ? b.twoPlusTdProb
              : b.anytimeTdProb;
        return pb - pa;
      });
  }, [liveRows, slateFilter, posFilter, teamFilter, market, search]);

  const topCandidates = filtered.slice(0, 6);
  const quotedCount = filtered.filter((r) =>
    market === "first"
      ? r.firstTdBookOdds !== null
      : market === "two_plus"
        ? r.twoPlusTdBookOdds !== null
        : r.anytimeBookOdds !== null,
  ).length;

  const vegasSlices = topCandidates.map((r) => {
    const quotedProb =
      market === "first"
        ? r.vegasFirstTdProb
        : market === "two_plus"
          ? r.vegasTwoPlusTdProb
          : r.vegasAnytimeProb;
    const val = quotedProb !== null ? quotedProb * 100 : r.vegasShareTeamBudgetPct;
    return {
      label: r.name,
      team: r.team,
      value: val,
      display: quotedProb !== null ? `${(quotedProb * 100).toFixed(1)}%` : `${val.toFixed(1)}% bgt`,
    };
  });

  const modelSlices = topCandidates.map((r) => {
    const p =
      market === "first"
        ? r.firstTdProb
        : market === "two_plus"
          ? r.twoPlusTdProb
          : r.anytimeTdProb;
    return {
      label: r.name,
      team: r.team,
      value: p * 100,
      display: `${(p * 100).toFixed(1)}%`,
    };
  });

  return (
    <div className="space-y-6" data-testid="td-board">
      <section className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-[#FF4D2E]">
              Week {snapshot.meta.week} Touchdown Report | {snapshot.meta.slateGames} Games
            </p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-[#EDE8E0]">
              2026 Red-Zone &amp; Goal-Line TD Model
            </h2>
            <p className="mt-1 max-w-3xl text-xs text-[#C4BFB6]">
              Built from 2026 play-by-play red-zone carries, targets, inside-5 snaps, rolling
              TD rates, Vegas implied team totals, and position TD defense ranks.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <span
              data-testid="td-board-source"
              className="rounded-full border border-[#FF4D2E]/40 bg-[#FF4D2E]/10 px-3 py-1 font-mono text-[11px] font-semibold uppercase tracking-wider text-[#FF4D2E]"
            >
              Source: 2026 W1-W13 Live Feed ({filtered.length} players)
            </span>
            <span className="rounded-full border border-[#23262E] bg-[#08090C] px-3 py-1 font-mono text-[11px] text-[#C4BFB6]">
              {quotedCount > 0
                ? `${quotedCount} quoted prices`
                : "Book odds unquoted in public feed"}
            </span>
          </div>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              Slate
            </label>
            <select
              aria-label="Slate filter"
              value={slateFilter}
              onChange={(e) => setSlateFilter(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              <option value="ALL">All Games ({snapshot.meta.slateGames})</option>
              {snapshot.slates
                .filter((s) => s !== "ALL")
                .map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
            </select>
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              Market
            </label>
            <select
              aria-label="TD market filter"
              value={market}
              onChange={(e) => setMarket(e.target.value as TdMarketKey)}
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              <option value="anytime">Anytime TD</option>
              <option value="first">First TD</option>
              <option value="two_plus">2+ TDs</option>
            </select>
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              Team
            </label>
            <select
              aria-label="Team filter"
              value={teamFilter}
              onChange={(e) => setTeamFilter(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              <option value="ALL">All Teams</option>
              {liveTeams.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <div className="lg:col-span-2">
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              Search Player or Matchup
            </label>
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="e.g. Jahmyr Gibbs, DET @ ATL"
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 text-xs text-[#EDE8E0] placeholder:text-[#8F8A82] focus:border-[#FF4D2E] focus:outline-none"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          {(["ALL", "QB", "RB", "WR", "TE"] as const).map((pos) => (
            <button
              key={pos}
              type="button"
              onClick={() => setPosFilter(pos)}
              className={`rounded-lg border px-3 py-1.5 font-mono text-xs font-semibold transition-colors ${
                posFilter === pos
                  ? "border-[#FF4D2E] bg-[#FF4D2E] text-white"
                  : "border-[#23262E] bg-[#08090C] text-[#C4BFB6] hover:border-[#FF4D2E]/60"
              }`}
            >
              {pos}
            </button>
          ))}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-2" data-testid="td-donut-charts">
        <DonutShareChart
          testId="td-vegas-donut"
          title={
            quotedCount > 0 ? "Vegas Implied TD Share" : "Vegas Team TD Budget Share"
          }
          subtitle={
            quotedCount > 0
              ? "Live Sportsbook Implied Probability"
              : "Team Vegas Total Share (Book Odds Unquoted)"
          }
          slices={vegasSlices}
        />
        <DonutShareChart
          testId="td-model-donut"
          title="Galaxy Sim TD Probability"
          subtitle={
            market === "first"
              ? "First TD Model Share"
              : market === "two_plus"
                ? "2+ TD Model Share"
                : "Anytime TD Model Share"
          }
          slices={modelSlices}
        />
      </section>

      <section className="overflow-hidden rounded-2xl border border-[#23262E] bg-[#12141A]">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#23262E] px-5 py-3">
          <span className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#EDE8E0]">
            Multi-Factor TD Heatmap ({filtered.length} Active Players)
          </span>
          <span className="font-mono text-[11px] text-[#8F8A82]">
            Hover any column header for explanation · Def Rank: 1 = Toughest | 32 = Easiest
          </span>
        </div>

      <div className="min-w-0">
        <div className="mb-1 text-[11px] text-[#8F8A82] xl:hidden">
          Scroll table sideways to view all matchup &amp; defense columns -&gt;
        </div>
        <div className="overflow-x-auto pb-2">
          <table className="w-full min-w-[900px] border-collapse text-left text-[11px]">
            <thead>
              <tr className="border-b border-[#23262E] bg-[#08090C] font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
                <th colSpan={4} className="border-r border-[#23262E] px-3 py-2 text-[#EDE8E0]">
                  Player Info
                </th>
                <th colSpan={4} className="border-r border-[#23262E] px-3 py-2 text-[#FF4D2E]">
                  TD Odds &amp; Edge
                </th>
                <th colSpan={5} className="border-r border-[#23262E] px-3 py-2 text-verify">
                  Red-Zone &amp; Goal-Line Usage
                </th>
                <th colSpan={4} className="border-r border-[#23262E] px-3 py-2 text-[#C4BFB6]">
                  Splits &amp; Environment
                </th>
                <th colSpan={4} className="border-r border-[#23262E] px-3 py-2 text-ion-white">
                  Rolling TDs/Game
                </th>
                <th colSpan={3} className="px-3 py-2 text-caution">
                  Net Def vs Pos
                </th>
              </tr>
              <tr className="border-b border-[#23262E] bg-[#191C23] font-mono text-[10px] uppercase text-[#C4BFB6]">
                <ColumnHeaderTooltip label="Player" tip="Player name and current injury note if listed." tooltipAlign="left" className="px-2.5 py-2" />
                <ColumnHeaderTooltip label="Pos" tip="Offensive position (QB, RB, WR, TE)." tooltipAlign="left" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Matchup" tip="Player team and opposing defense for this week." tooltipAlign="left" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="DK Sal" tip="DraftKings salary for this player." align="right" className="border-r border-[#23262E] px-1.5 py-2" />

                <ColumnHeaderTooltip label="Book" tip="Sportsbook quoted touchdown odds, or No Quote when public odds are not posted." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Model %" tip="Galaxy estimated chance of scoring this touchdown market." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Edge" tip="Difference between our Model % and the sportsbook implied probability." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Score" tip="Overall conviction score out of 100 based on red-zone role and matchup." align="right" className="border-r border-[#23262E] px-1.5 py-2" />

                <ColumnHeaderTooltip label="RZ Car" tip="Red-zone rushing attempts (inside the opponent 20-yard line) this season." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="RZ Tgt" tip="Red-zone pass targets (inside the opponent 20-yard line) this season." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="In-5" tip="Goal-line carries plus targets inside the 5-yard line." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="RZ TD" tip="Total touchdowns scored from inside the red zone this season." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="L2/L4/L8" tip="Red-zone touches over the last 2, 4, and 8 games to spot recent role changes." align="right" className="border-r border-[#23262E] px-1.5 py-2" />

                <ColumnHeaderTooltip label="H/A" tip="Playing at Home or Away this week." align="center" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Env" tip="Stadium environment (Dome or Outdoor weather)." align="center" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Imp Tot" tip="Vegas implied team points expected by sportsbooks." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Imp Diff" tip="How much higher or lower this team implied total is vs. season average." align="right" className="border-r border-[#23262E] px-1.5 py-2" />

                <ColumnHeaderTooltip label="L4" tip="Average touchdowns per game over the last 4 games." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="L8" tip="Average touchdowns per game over the last 8 games." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="L16" tip="Average touchdowns per game over the last 16 games." align="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Sea" tip="Season average touchdowns per game." align="right" className="border-r border-[#23262E] px-1.5 py-2" />

                <ColumnHeaderTooltip label="L2" tip="Opponent defense touchdown rank vs. this position over their last 2 games (#32 = easiest)." align="right" tooltipAlign="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="L4" tip="Opponent defense touchdown rank vs. this position over their last 4 games (#32 = easiest)." align="right" tooltipAlign="right" className="px-1.5 py-2" />
                <ColumnHeaderTooltip label="Sea" tip="Full-season defense touchdown rank vs. this position (#32 = easiest)." align="right" tooltipAlign="right" className="px-2 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-[#23262E]">
              {filtered.slice(0, 80).map((row) => {
                const prob =
                  market === "first"
                    ? row.firstTdProb
                    : market === "two_plus"
                      ? row.twoPlusTdProb
                      : row.anytimeTdProb;
                const bookOdds =
                  market === "first"
                    ? row.firstTdBookOdds
                    : market === "two_plus"
                      ? row.twoPlusTdBookOdds
                      : row.anytimeBookOdds;
                const edge =
                  market === "first"
                    ? row.firstTdEdgePct
                    : market === "two_plus"
                      ? row.twoPlusEdgePct
                      : row.anytimeEdgePct;

                return (
                  <tr
                    key={row.playerId}
                    data-testid="td-board-row"
                    className="hover:bg-[#191C23]/80"
                  >
                    <td className="px-3 py-2.5">
                      <div className="font-semibold text-[#EDE8E0]">{row.name}</div>
                      {row.injuryStatus && (
                        <span className="font-mono text-[10px] text-caution">
                          {row.injuryStatus}
                        </span>
                      )}
                    </td>
                    <td className="px-1.5 py-2.5">
                      <span
                        className={`inline-block rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${getPositionBadgeClass(row.pos)}`}
                      >
                        {row.pos}
                      </span>
                    </td>
                    <td className="px-1.5 py-2.5 font-mono text-[11px] text-[#C4BFB6]">
                      <span className="font-semibold text-[#EDE8E0]">{row.team}</span> vs {row.opp}
                    </td>
                    <td className="border-r border-[#23262E] px-1.5 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {row.dkSalary ? `$${row.dkSalary.toLocaleString("en-US")}` : UNPRICED_DASH}
                    </td>

                    <td className="px-1.5 py-2.5 text-right">
                      <AffiliateOddsButton
                        bookSlug="draftkings"
                        bookName={bookOdds !== null ? "DK" : "Feed"}
                        label={bookOdds !== null ? formatAmericanOdds(bookOdds) : "No Quote"}
                        marketType={market}
                        gameSlug={row.matchup.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}
                        isPartnerActive={false}
                        affiliateSlot="td-odds-pill"
                        affiliateMarket={market}
                        affiliatePlayer={row.name}
                        affiliateOdds={bookOdds ?? ""}
                        title={
                          bookOdds !== null
                            ? `Live quoted price: ${formatAmericanOdds(bookOdds)}`
                            : "No book price quoted in public feed"
                        }
                        className={
                          bookOdds !== null
                            ? "border-[#FF4D2E]/50 bg-[#FF4D2E]/10 px-2 py-0.5 text-[11px] font-semibold text-[#EDE8E0] hover:bg-[#FF4D2E]/25"
                            : "border-[#23262E] bg-[#08090C] px-2 py-0.5 text-[11px] font-semibold text-[#8F8A82]"
                        }
                      />
                    </td>
                    <td
                      className={`px-1.5 py-2.5 text-right font-mono font-semibold ${heatCell(prob, 0.55, 0.12)}`}
                    >
                      {formatPct(prob)}
                    </td>
                    <td
                      data-testid="td-board-edge"
                      className={`px-1.5 py-2.5 text-right font-mono ${
                        edge === null
                          ? "text-[#8F8A82]"
                          : edge >= 0
                            ? "text-verify"
                            : "text-alert"
                      }`}
                    >
                      {edge === null ? UNPRICED_DASH : `${edge >= 0 ? "+" : ""}${edge.toFixed(1)}%`}
                    </td>
                    <td className="border-r border-[#23262E] px-1.5 py-2.5 text-right font-mono font-semibold text-[#EDE8E0]">
                      {row.confidence}/100
                    </td>

                    <td className={`px-1.5 py-2.5 text-right font-mono ${heatCell(row.rzCarries, 20, 1)}`}>
                      {row.rzCarries}
                    </td>
                    <td className={`px-1.5 py-2.5 text-right font-mono ${heatCell(row.rzTargets, 14, 1)}`}>
                      {row.rzTargets}
                    </td>
                    <td className={`px-1.5 py-2.5 text-right font-mono font-semibold ${heatCell(row.inside5, 10, 0)}`}>
                      {row.inside5}
                    </td>
                    <td className="px-1.5 py-2.5 text-right font-mono text-[#EDE8E0]">
                      {row.rzTds}
                    </td>
                    <td className="border-r border-[#23262E] px-1.5 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {row.rzTouchesL2}/{row.rzTouchesL4}/{row.rzTouchesL8}
                    </td>

                    <td className="px-1.5 py-2.5 text-center font-mono text-[#C4BFB6]">
                      {row.homeAway}
                    </td>
                    <td className="px-1.5 py-2.5 text-center font-mono text-[#C4BFB6]">
                      {row.env}
                    </td>
                    <td
                      className={`px-1.5 py-2.5 text-right font-mono ${heatCell(row.impliedTeamTotal ?? 21, 27, 17)}`}
                    >
                      {row.impliedTeamTotal !== null ? row.impliedTeamTotal.toFixed(1) : UNPRICED_DASH}
                    </td>
                    <td
                      className={`border-r border-[#23262E] px-1.5 py-2.5 text-right font-mono ${heatCell(row.impDiff ?? 0, 6, -6)}`}
                    >
                      {row.impDiff !== null
                        ? `${row.impDiff > 0 ? "+" : ""}${row.impDiff.toFixed(1)}`
                        : UNPRICED_DASH}
                    </td>

                    <td className={`px-1.5 py-2.5 text-right font-mono ${heatCell(row.tdsPerGameL4, 1.0, 0.1)}`}>
                      {row.tdsPerGameL4.toFixed(2)}
                    </td>
                    <td className="px-1.5 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {row.tdsPerGameL8.toFixed(2)}
                    </td>
                    <td className="px-1.5 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {row.tdsPerGameL16.toFixed(2)}
                    </td>
                    <td className={`border-r border-[#23262E] px-1.5 py-2.5 text-right font-mono ${heatCell(row.tdsPerGameSeason, 0.9, 0.1)}`}>
                      {row.tdsPerGameSeason.toFixed(2)}
                    </td>

                    <td className={`px-1.5 py-2.5 text-right font-mono ${heatCell(row.defTdRankL2, 28, 5)}`}>
                      {row.defTdRankL2}
                    </td>
                    <td className={`px-1.5 py-2.5 text-right font-mono ${heatCell(row.defTdRankL4, 28, 5)}`}>
                      {row.defTdRankL4}
                    </td>
                    <td className={`px-1.5 py-2.5 text-right font-mono font-semibold ${heatCell(row.defTdRankSeason, 28, 5)}`}>
                      {row.defTdRankSeason}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        </div>

        <p className="border-t border-[#23262E] px-5 py-3 text-[11px] text-[#8F8A82]">
          {snapshot.meta.notes} Unquoted markets show No Quote instead of fabricated odds.
        </p>
      </section>
    </div>
  );
}

export default TdBoard;
