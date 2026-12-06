"use client";

import React, { useEffect, useMemo, useState, type ReactNode } from "react";
import Link from "next/link";
import type { NbaPropCheatsheetRow, NbaPropsApiPayload } from "@/app/api/props/nba/route";

const MARKET_FILTERS = ["All", "PTS", "REB", "AST", "3PM", "PRA", "STL", "BLK"] as const;
type MarketFilter = (typeof MARKET_FILTERS)[number];
type SortKey = "conviction" | "edge";

function formatOdds(odds: number): string {
  return odds > 0 ? `+${odds}` : `${odds}`;
}

function formatSplitRatio(hits: number | null, total: 5 | 10): string {
  if (hits === null || !Number.isFinite(hits)) return "--";
  const clamped = Math.min(total, Math.max(0, Math.round(hits)));
  return `${clamped}/${total}`;
}

function HitRateBar({
  label,
  hits,
  total,
}: {
  label: string;
  hits: number | null;
  total: 5 | 10;
}): JSX.Element {
  const pct =
    hits === null ? 0 : Math.min(100, Math.max(0, Math.round((hits / total) * 100)));
  const fillClass =
    hits === null
      ? "bg-[#31353F]"
      : pct >= 60
        ? "bg-[#38BDF8]"
        : pct >= 40
          ? "bg-[#8F8A82]"
          : "bg-[#FF4D2E]/70";

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-[11px] tabular-nums">
        <span className="uppercase tracking-[0.08em] text-[#8F8A82]">{label}</span>
        <span className="font-medium text-[#EDE8E0]">{formatSplitRatio(hits, total)}</span>
      </div>
      <div className="h-1.5 w-24 overflow-hidden rounded-full bg-[#1F232E]">
        <div className={`h-full rounded-full ${fillClass}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

function isAltHit(value: number, line: number, side: "OVER" | "UNDER"): boolean {
  return side === "OVER" ? value > line : value < line;
}

function L5GameLogChart({
  logs,
  activeLine,
  side,
  player,
}: {
  logs: readonly NonNullable<NbaPropCheatsheetRow["l5GameLogs"]>[number][];
  activeLine: number;
  side: "OVER" | "UNDER";
  player: string;
}): JSX.Element {
  const maxVal = Math.max(
    activeLine * 1.25,
    ...logs.map((g) => g.value),
    1,
  );

  return (
    <div
      className="mt-2.5 flex items-end gap-1.5 rounded border border-[#31353F]/70 bg-[#171A22]/70 px-2 py-1.5"
      aria-label={`L5 game logs for ${player}`}
    >
      {logs.map((g, idx) => {
        const hit = isAltHit(g.value, activeLine, side);
        const heightPct = Math.max(14, Math.min(100, Math.round((g.value / maxVal) * 100)));
        return (
          <div
            key={`${g.date}_${idx}`}
            className="flex flex-1 flex-col items-center gap-0.5"
            title={`${g.date} vs ${g.opponent}: ${g.value} (${hit ? "Hit" : "Miss"} vs ${activeLine})`}
          >
            <span className="text-[10px] font-medium tabular-nums text-[#EDE8E0]">
              {g.value}
            </span>
            <div className="flex h-10 w-3.5 items-end overflow-hidden rounded-sm bg-[#08090C]">
              <div
                className={`w-full rounded-sm transition-all ${
                  hit ? "bg-[#38BDF8]" : "bg-[#FF4D2E]/75"
                }`}
                style={{ height: `${heightPct}%` }}
                data-hit={hit ? "true" : "false"}
              />
            </div>
            <span className="text-[9px] uppercase tracking-[0.04em] text-[#8F8A82]">
              {g.opponent || "-"}
            </span>
          </div>
        );
      })}
    </div>
  );
}

export interface NbaPropCheatsheetProps {
  initialData?: NbaPropsApiPayload | null;
}

export function NbaPropCheatsheet({ initialData = null }: NbaPropCheatsheetProps): JSX.Element {
  const [data, setData] = useState<NbaPropsApiPayload | null>(initialData);
  const [loading, setLoading] = useState<boolean>(initialData === null);
  const [error, setError] = useState<string | null>(null);
  const [marketFilter, setMarketFilter] = useState<MarketFilter>("All");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [sortBy, setSortBy] = useState<SortKey>("conviction");
  const [paperOnly, setPaperOnly] = useState<boolean>(false);
  const [altIndexByRow, setAltIndexByRow] = useState<Record<string, number>>({});

  useEffect(() => {
    const needsFetch = initialData === null || initialData.unlocked === false;
    if (!needsFetch) return;
    let active = true;
    if (initialData === null) {
      setLoading(true);
    }
    fetch("/api/props/nba")
      .then(async (res) => {
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}`);
        }
        return (await res.json()) as NbaPropsApiPayload;
      })
      .then((payload) => {
        if (!active) return;
        setData(payload);
        setError(null);
      })
      .catch(() => {
        if (!active || initialData !== null) return;
        setError("Unable to load NBA prop board right now.");
      })
      .finally(() => {
        if (active && initialData === null) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [initialData]);

  const filteredRows = useMemo(() => {
    const rows: readonly NbaPropCheatsheetRow[] = data?.rows ?? [];
    const q = searchQuery.trim().toLowerCase();

    return rows
      .filter((row) => {
        if (marketFilter !== "All" && row.market !== marketFilter) return false;
        if (paperOnly && !row.isPaperPlay) return false;
        if (!q) return true;
        return (
          row.player.toLowerCase().includes(q) ||
          row.team.toLowerCase().includes(q) ||
          row.opponent.toLowerCase().includes(q) ||
          row.matchup.toLowerCase().includes(q)
        );
      })
      .sort((a, b) => {
        if (sortBy === "edge") {
          if (b.edgePct !== a.edgePct) return b.edgePct - a.edgePct;
          return b.conviction - a.conviction;
        }
        if (b.conviction !== a.conviction) return b.conviction - a.conviction;
        return b.edgePct - a.edgePct;
      });
  }, [data, marketFilter, searchQuery, sortBy, paperOnly]);

  const badgeLabel = data?.badge ?? "Shadow Calibration Research";
  const tierStatus = data?.tierStatus ?? "TIER_B";

  return (
    <section aria-label="NBA Player Prop Cheatsheet" className="space-y-6">
      <h1 className="text-2xl font-bold tracking-tight text-[#EDE8E0] sm:text-3xl">
        NBA Player Props
      </h1>

      {/* TIER_B Shadow Calibration Research Banner */}
      <div className="rounded-lg border border-[#38BDF8]/30 bg-[#101218] p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="rounded bg-[#38BDF8]/15 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#38BDF8]">
              {badgeLabel}
            </span>
            <span className="rounded border border-[#31353F] bg-[#171A22] px-2.5 py-1 text-[11px] font-medium uppercase tracking-[0.1em] text-[#C4BFB6]">
              {tierStatus}
            </span>
          </div>
          {data?.slateDate && (
            <span className="text-xs tabular-nums text-[#8F8A82]">
              Slate {data.slateDate} | {data.counts.total} props tracked
            </span>
          )}
        </div>
        <p className="mt-2.5 text-sm leading-relaxed text-[#C4BFB6]">
          NBA prop evaluations are in Shadow Calibration Research while live sample volume builds. Conviction scores are capped at 78/100 and no official public release plays are issued from this board.
        </p>
      </div>

      {/* Controls Bar: Market Pills + Search + Sort */}
      <div className="rounded-lg border border-[#31353F] bg-[#101218] p-4">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="NBA prop market filters">
            {MARKET_FILTERS.map((market) => {
              const active = marketFilter === market;
              const count =
                market === "All"
                  ? data?.counts.total ?? 0
                  : data?.counts.byMarket?.[market] ?? 0;
              return (
                <button
                  key={market}
                  type="button"
                  onClick={() => setMarketFilter(market)}
                  aria-pressed={active}
                  className={`rounded-md px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.08em] transition-colors ${
                    active
                      ? "bg-[#FF4D2E] text-[#08090C]"
                      : "border border-[#31353F] bg-[#171A22] text-[#C4BFB6] hover:border-[#8F8A82] hover:text-[#EDE8E0]"
                  }`}
                >
                  {market}
                  {data ? ` (${count})` : ""}
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search player or team..."
              aria-label="Search NBA player or team"
              className="min-h-[38px] w-full rounded-md border border-[#31353F] bg-[#171A22] px-3 text-sm text-[#EDE8E0] placeholder:text-[#8F8A82] focus:border-[#38BDF8] focus:outline-none sm:w-56"
            />
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortKey)}
              aria-label="Sort NBA props"
              className="min-h-[38px] rounded-md border border-[#31353F] bg-[#171A22] px-3 text-xs font-semibold uppercase tracking-[0.08em] text-[#EDE8E0] focus:border-[#38BDF8] focus:outline-none"
            >
              <option value="conviction">Sort: Conviction</option>
              <option value="edge">Sort: Edge</option>
            </select>
            <button
              type="button"
              onClick={() => setPaperOnly((prev) => !prev)}
              aria-pressed={paperOnly}
              className={`min-h-[38px] rounded-md border px-3 text-xs font-semibold uppercase tracking-[0.08em] transition-colors ${
                paperOnly
                  ? "border-[#38BDF8] bg-[#38BDF8]/15 text-[#38BDF8]"
                  : "border-[#31353F] bg-[#171A22] text-[#C4BFB6] hover:text-[#EDE8E0]"
              }`}
            >
              Paper Candidates Only
            </button>
          </div>
        </div>
      </div>

      {/* Cheatsheet Table */}
      {loading ? (
        <div className="rounded-lg border border-[#31353F] bg-[#101218] p-8 text-center text-sm text-[#8F8A82]">
          Loading NBA prop cheatsheet...
        </div>
      ) : error ? (
        <div className="rounded-lg border border-[#FF4D2E]/40 bg-[#101218] p-6 text-sm text-[#FF4D2E]">
          {error}
        </div>
      ) : filteredRows.length === 0 ? (
        <div className="rounded-lg border border-[#31353F] bg-[#101218] p-8 text-center text-sm text-[#C4BFB6]">
          No NBA props match the current market or search filter.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-[#31353F] bg-[#101218]">
          <table className="w-full min-w-[920px] border-collapse text-left text-sm text-[#EDE8E0]">
            <thead>
              <tr className="border-b border-[#31353F] bg-[#171A22] text-[11px] uppercase tracking-[0.1em] text-[#8F8A82]">
                <th className="px-4 py-3.5 font-medium">Player / Matchup</th>
                <th className="px-4 py-3.5 font-medium">Market &amp; Line</th>
                <th className="px-4 py-3.5 font-medium">Consensus Fair / Delta</th>
                <th className="px-4 py-3.5 font-medium">L5 / L10 Splits</th>
                <th className="px-4 py-3.5 font-medium">Defense &amp; Spot</th>
                <th className="px-4 py-3.5 font-medium">Conviction</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#31353F]/70 tabular-nums">
              {filteredRows.map((row) => {
                const safeConviction = Math.min(78, Math.max(0, Math.round(row.conviction)));
                const altLines = row.altLines ?? [];
                const defaultAltIdx = Math.max(
                  0,
                  altLines.findIndex((a) => Math.abs(a.line - row.line) < 1e-6),
                );
                const storedAltIdx = altIndexByRow[row.id];
                const activeAltIdx =
                  storedAltIdx !== undefined
                    ? Math.min(Math.max(0, storedAltIdx), Math.max(0, altLines.length - 1))
                    : defaultAltIdx;
                const activeAlt = altLines[activeAltIdx];
                const activeLine = activeAlt ? activeAlt.line : row.line;
                const isAltSelected = Math.abs(activeLine - row.line) >= 1e-6;

                const l5Logs = row.l5GameLogs ?? [];
                const l10Logs = row.l10GameLogs ?? [];
                const dynamicL5Hits =
                  l5Logs.length >= 5
                    ? l5Logs.filter((g) => isAltHit(g.value, activeLine, row.side)).length
                    : isAltSelected || row.l5HitRate === null
                      ? null
                      : Math.round((row.l5HitRate / 100) * 5);
                const dynamicL10Hits =
                  l10Logs.length >= 10
                    ? l10Logs.filter((g) => isAltHit(g.value, activeLine, row.side)).length
                    : isAltSelected || row.l10HitRate === null
                      ? null
                      : Math.round((row.l10HitRate / 100) * 10);
                const lineDelta =
                  row.fairLine !== null
                    ? row.side === "OVER"
                      ? row.fairLine - activeLine
                      : activeLine - row.fairLine
                    : null;
                const deltaSign = lineDelta !== null && lineDelta >= 0 ? "+" : "";

                return (
                  <tr
                    key={row.id}
                    className="transition-colors hover:bg-[#171A22]/80"
                  >
                    <td className="px-4 py-4 align-top">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-[#EDE8E0]">{row.player}</span>
                        {row.isPaperPlay && (
                          <span className="rounded bg-[#38BDF8]/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-[#38BDF8]">
                            Paper Candidate
                          </span>
                        )}
                      </div>
                      <div className="mt-1 text-xs uppercase tracking-[0.08em] text-[#8F8A82]">
                        {row.team} vs {row.opponent} ({row.matchup})
                      </div>
                      <p className="mt-2 max-w-md text-xs leading-relaxed text-[#C4BFB6]">
                        {row.reason}
                      </p>
                    </td>

                    <td className="px-4 py-4 align-top">
                      <div className="inline-flex items-center gap-1.5 rounded bg-[#171A22] px-2.5 py-1 text-xs font-semibold uppercase tracking-[0.08em] text-[#EDE8E0]">
                        <span>{row.market}</span>
                        <span className={row.side === "OVER" ? "text-[#38BDF8]" : "text-[#FF4D2E]"}>
                          {row.side} {activeLine}
                        </span>
                      </div>
                      <div className="mt-1.5 text-xs text-[#8F8A82]">
                        Price {formatOdds(row.americanOdds)}
                        {isAltSelected ? ` | Base ${row.line}` : ""}
                      </div>
                      {altLines.length > 1 && (
                        <div className="mt-2.5 w-36 space-y-1">
                          <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.08em] text-[#8F8A82]">
                            <span>Alt Line</span>
                            <span className="font-semibold text-[#38BDF8]">{activeLine}</span>
                          </div>
                          <input
                            type="range"
                            min={0}
                            max={altLines.length - 1}
                            step={1}
                            value={activeAltIdx}
                            onChange={(e) => {
                              const nextIdx = Number(e.target.value);
                              setAltIndexByRow((prev) => ({
                                ...prev,
                                [row.id]: nextIdx,
                              }));
                            }}
                            aria-label={`Alt line slider for ${row.player} ${row.market}`}
                            className="h-1.5 w-full cursor-pointer accent-[#38BDF8]"
                          />
                          <div className="flex justify-between text-[10px] text-[#8F8A82]">
                            <span>{altLines[0]?.line}</span>
                            <span>{altLines[altLines.length - 1]?.line}</span>
                          </div>
                        </div>
                      )}
                    </td>

                    <td className="px-4 py-4 align-top">
                      <div className="font-semibold text-[#EDE8E0]">
                        Fair {row.fairLine !== null ? row.fairLine.toFixed(1) : "--"}
                      </div>
                      <div
                        className={`mt-1 text-xs font-semibold ${
                          lineDelta !== null && lineDelta >= 0.5
                            ? "text-[#38BDF8]"
                            : "text-[#C4BFB6]"
                        }`}
                      >
                        {lineDelta !== null
                          ? `Delta ${deltaSign}${lineDelta.toFixed(1)}`
                          : "Delta --"}
                      </div>
                      <div className="mt-1 text-[11px] text-[#8F8A82]">{row.statusLabel}</div>
                    </td>

                    <td className="px-4 py-4 align-top">
                      <div className="space-y-2">
                        <HitRateBar label="L5" hits={dynamicL5Hits} total={5} />
                        <HitRateBar label="L10" hits={dynamicL10Hits} total={10} />
                      </div>
                      {l5Logs.length > 0 && (
                        <L5GameLogChart
                          logs={l5Logs}
                          activeLine={activeLine}
                          side={row.side}
                          player={row.player}
                        />
                      )}
                    </td>

                    <td className="px-4 py-4 align-top">
                      <div className="text-xs font-semibold text-[#EDE8E0]">
                        Def #{row.defensiveMatchup.rank}/{row.defensiveMatchup.totalTeamsRated}
                      </div>
                      <div className="mt-1 text-xs text-[#C4BFB6]">
                        {row.defensiveMatchup.label}
                      </div>
                      <div className="mt-1 text-[11px] text-[#8F8A82]">
                        {row.defensiveMatchup.spotTag} | Pace {row.defensiveMatchup.paceFactor.toFixed(2)}x
                      </div>
                    </td>

                    <td className="px-4 py-4 align-top">
                      <span className="inline-flex items-center rounded-md border border-[#38BDF8]/35 bg-[#171A22] px-2.5 py-1 text-xs font-bold text-[#EDE8E0]">
                        {safeConviction}/100
                      </span>
                      <div className="mt-1.5 text-[10px] uppercase tracking-[0.08em] text-[#8F8A82]">
                        {row.badge}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {data?.unlocked === false && (data.hiddenCount ?? 0) > 0 && (
        <div
          data-testid="nba-props-paywall"
          className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-[#FF4D2E]/50 bg-[#101218] p-5"
        >
          <div>
            <p className="font-mono text-xs font-semibold uppercase tracking-[0.12em] text-[#FF4D2E]">
              Unlock All {data.counts.total} NBA Player Props
            </p>
            <p className="mt-1 max-w-2xl text-xs leading-relaxed text-[#C4BFB6]">
              Showing 3 player props in free preview. {data.hiddenCount} additional NBA props unlock with GSE Pro ($39/mo).
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/auth/signin"
              className="inline-flex min-h-[44px] items-center justify-center rounded-md border border-[#31353F] px-4 font-mono text-xs font-semibold uppercase tracking-wider text-[#EDE8E0] hover:border-[#FF4D2E]"
            >
              Member Sign In
            </Link>
            <Link
              href="/pricing"
              className="inline-flex min-h-[44px] items-center justify-center rounded-md bg-[#FF4D2E] px-4 font-mono text-xs font-bold uppercase tracking-wider text-[#08090C] hover:bg-[#FF7A5C]"
            >
              Go Pro ($39/mo)
            </Link>
          </div>
        </div>
      )}
    </section>
  );
}

export interface PropsSportTabsProps {
  nflContent: ReactNode;
  nbaInitialData?: NbaPropsApiPayload | null;
  defaultSport?: "nfl" | "nba";
}

export function PropsSportTabs({
  nflContent,
  nbaInitialData = null,
  defaultSport = "nfl",
}: PropsSportTabsProps): JSX.Element {
  const [sport, setSport] = useState<"nfl" | "nba">(defaultSport);

  return (
    <div>
      <div
        role="tablist"
        aria-label="Props sport selector"
        className="mb-8 inline-flex rounded-lg border border-[#31353F] bg-[#101218] p-1"
      >
        <button
          type="button"
          role="tab"
          aria-selected={sport === "nfl"}
          onClick={() => setSport("nfl")}
          className={`rounded-md px-5 py-2 text-xs font-bold uppercase tracking-[0.12em] transition-colors ${
            sport === "nfl"
              ? "bg-[#FF4D2E] text-[#08090C]"
              : "text-[#C4BFB6] hover:text-[#EDE8E0]"
          }`}
        >
          NFL
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={sport === "nba"}
          onClick={() => setSport("nba")}
          className={`rounded-md px-5 py-2 text-xs font-bold uppercase tracking-[0.12em] transition-colors ${
            sport === "nba"
              ? "bg-[#38BDF8] text-[#08090C]"
              : "text-[#C4BFB6] hover:text-[#EDE8E0]"
          }`}
        >
          NBA
        </button>
      </div>

      {sport === "nfl" ? (
        <div role="tabpanel" aria-label="NFL Props">
          {nflContent}
        </div>
      ) : (
        <div role="tabpanel" aria-label="NBA Props">
          <NbaPropCheatsheet initialData={nbaInitialData} />
        </div>
      )}
    </div>
  );
}
