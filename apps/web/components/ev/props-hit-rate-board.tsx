"use client";

import { useMemo, useState } from "react";
import { AffiliateOddsButton } from "@/components/affiliate/affiliate-odds-button";
import { ColumnHeaderTooltip } from "@/components/ui/column-header-tooltip";
import { filterUpcomingNflRows, isUpcomingNflMatchup } from "@/lib/nfl-analytics/live-game-filter";
import rawSnapshot from "@/lib/nfl-analytics/props-hit-rates-snapshot.json";
import { getPositionBadgeClass } from "@/lib/ui/position-colors";
import type {
  PropHitRateRow,
  PropMarketType,
  PropsHitRatesSnapshot,
  RoleShiftBadge,
} from "@/lib/nfl-analytics/types";

const SNAPSHOT = rawSnapshot as PropsHitRatesSnapshot;

function roleShiftBadgeClass(badge: RoleShiftBadge): string {
  switch (badge) {
    case "ROLE_EXPANDED":
      return "border-signal/40 bg-signal/15 text-signal-soft";
    case "WEAPONS_DEPLETED":
    case "WEATHER_WIND_SHOCK":
      return "border-caution/40 bg-caution/15 text-caution";
    default:
      return "border-alert/40 bg-alert/15 text-alert";
  }
}

function roleShiftBadgeLabel(badge: RoleShiftBadge): string {
  switch (badge) {
    case "ROLE_EXPANDED":
      return "Role Expanded";
    case "WEAPONS_DEPLETED":
      return "Weapons Depleted";
    case "WEATHER_WIND_SHOCK":
      return "Weather / Wind";
    default:
      return "Stale Under Trap";
  }
}

type SideFilter = "BOTH" | "OVER" | "UNDER";
type SortKey = "ev" | "l5" | "season" | "edge";

function SeasonSvgRing({ rate }: { rate: number }) {
  const r = 16;
  const c = 2 * Math.PI * r;
  const clamped = Math.max(0, Math.min(100, rate));
  const strokeLen = (clamped / 100) * c;
  const color = clamped >= 65 ? "#34D399" : clamped >= 45 ? "#FF4D2E" : "#FB7185";

  return (
    <div className="inline-flex items-center gap-2">
      <svg viewBox="0 0 40 40" className="h-10 w-10 -rotate-90" role="img" aria-label={`Season rate ${clamped.toFixed(0)}%`}>
        <circle cx="20" cy="20" r={r} fill="none" stroke="#191C23" strokeWidth="4" />
        <circle
          cx="20"
          cy="20"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="4"
          strokeDasharray={`${strokeLen} ${c - strokeLen}`}
          strokeLinecap="round"
        />
      </svg>
      <span className="font-mono text-xs font-semibold text-[#EDE8E0]">
        {clamped.toFixed(0)}%
      </span>
    </div>
  );
}

function HitRateBar({ hits, games, rate, label }: { hits: number; games: number; rate: number; label: string }) {
  const clamped = Math.max(0, Math.min(100, rate));
  const barClass =
    clamped >= 70 ? "bg-verify" : clamped >= 50 ? "bg-[#FF4D2E]" : "bg-alert";

  return (
    <div className="min-w-[92px]">
      <div className="flex items-center justify-between font-mono text-[10px] text-[#C4BFB6]">
        <span>{label}</span>
        <span className="font-semibold text-[#EDE8E0]">
          {hits}/{games} ({clamped.toFixed(0)}%)
        </span>
      </div>
      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-[#191C23]">
        <div className={`h-full rounded-full ${barClass}`} style={{ width: `${clamped}%` }} />
      </div>
    </div>
  );
}

export function PropsHitRateBoard({
  snapshot = SNAPSHOT,
}: {
  snapshot?: PropsHitRatesSnapshot;
}) {
  const [propFilter, setPropFilter] = useState<"ALL" | PropMarketType>("ALL");
  const [bookFilter, setBookFilter] = useState<string>("ALL");
  const [sideFilter, setSideFilter] = useState<SideFilter>("BOTH");
  const [teamFilter, setTeamFilter] = useState<string>("ALL");
  const [sortBy, setSortBy] = useState<SortKey>("ev");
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
        if (propFilter !== "ALL" && r.propType !== propFilter) return false;
        if (bookFilter !== "ALL" && r.book !== bookFilter) return false;
        if (sideFilter !== "BOTH" && r.recommendedSide !== sideFilter) return false;
        if (teamFilter !== "ALL" && r.team !== teamFilter) return false;
        if (q && !r.name.toLowerCase().includes(q) && !r.matchup.toLowerCase().includes(q)) {
          return false;
        }
        return true;
      })
      .sort((a: PropHitRateRow, b: PropHitRateRow) => {
        if (sortBy === "l5") return b.l5Rate - a.l5Rate || b.evPct - a.evPct;
        if (sortBy === "season") return b.seasonRate - a.seasonRate || b.evPct - a.evPct;
        if (sortBy === "edge") return b.edgePct - a.edgePct || b.evPct - a.evPct;
        return b.evPct - a.evPct || b.l5Rate - a.l5Rate;
      });
  }, [liveRows, propFilter, bookFilter, sideFilter, teamFilter, sortBy, search]);

  return (
    <section
      data-testid="props-hit-rate-board"
      className="mt-10 rounded-2xl border border-[#23262E] bg-[#12141A] p-5"
    >
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#23262E] pb-5">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-[#FF4D2E]">
            NFL Week {snapshot.meta.week} Props &amp; Hit-Rate Analyzer
          </p>
          <h2 className="mt-1 font-display text-2xl font-semibold text-[#EDE8E0]">
            NFL Week {snapshot.meta.week} Player Props Board
          </h2>
          <p className="mt-1 max-w-3xl text-xs text-[#C4BFB6]">
            Upcoming Week {snapshot.meta.week} games only (finished games are hidden automatically).
            Hover any underlined column header for a plain-English explanation.
          </p>
        </div>
        <span className="rounded-full border border-signal/35 bg-signal/10 px-3 py-1 font-mono text-[11px] font-semibold text-signal-soft">
          {filtered.length} Props Ranked
        </span>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <div>
          <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            Prop Type
          </label>
          <select
            aria-label="Prop type filter"
            value={propFilter}
            onChange={(e) => setPropFilter(e.target.value as "ALL" | PropMarketType)}
            className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
          >
            <option value="ALL">All Props ({liveRows.length})</option>
            {snapshot.propTypes.map((pt) => (
              <option key={pt} value={pt}>
                {pt}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            Books
          </label>
          <select
            aria-label="Book filter"
            value={bookFilter}
            onChange={(e) => setBookFilter(e.target.value)}
            className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
          >
            <option value="ALL">All Books</option>
            {snapshot.books.map((bk) => (
              <option key={bk} value={bk}>
                {bk}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            Side
          </label>
          <select
            aria-label="Side filter"
            value={sideFilter}
            onChange={(e) => setSideFilter(e.target.value as SideFilter)}
            className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
          >
            <option value="BOTH">Both (Over / Under)</option>
            <option value="OVER">Over Only</option>
            <option value="UNDER">Under Only</option>
          </select>
        </div>

        <div>
          <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            Teams
          </label>
          <select
            aria-label="Team filter"
            value={teamFilter}
            onChange={(e) => setTeamFilter(e.target.value)}
            className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
          >
            <option value="ALL">All Teams</option>
            {liveTeams.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            Sort By
          </label>
          <select
            aria-label="Sort props"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as SortKey)}
            className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
          >
            <option value="ev">Best Value (+EV %)</option>
            <option value="l5">Last 5 Rate</option>
            <option value="season">Season Rate</option>
            <option value="edge">Model Edge %</option>
          </select>
        </div>

        <div>
          <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            Search
          </label>
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Player or team..."
            className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 text-xs text-[#EDE8E0] placeholder:text-[#8F8A82] focus:border-[#FF4D2E] focus:outline-none"
          />
        </div>
      </div>

      <div className="mt-5 overflow-x-auto rounded-xl border border-[#23262E] bg-[#08090C]">
        <table className="w-full min-w-[980px] border-collapse text-left text-xs">
          <thead className="border-b border-[#23262E] bg-[#191C23] font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            <tr>
              <ColumnHeaderTooltip
                label="Player / Matchup"
                tip="Player name, position, upcoming matchup, and any recent role or injury context."
                tooltipAlign="left"
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="Market & Line"
                tip="Stat category, recommended Over/Under side, line, and best quoted odds."
                tooltipAlign="left"
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="Last 5"
                tip="How many of the last 5 games this player cleared this prop line."
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="Last 10"
                tip="How many of the last 10 games this player cleared this prop line."
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="Season %"
                tip="Full 2026 season clearing percentage for this line."
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="Last Game"
                tip="Actual stat total this player recorded in their most recent game."
                align="right"
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="Model Proj"
                tip="Galaxy projection for this stat based on matchup, pace, and recent usage."
                align="right"
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="Score"
                tip="Overall conviction rating out of 100. Higher means cleaner evidence across hit rate and matchup."
                align="right"
                tooltipAlign="right"
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="Edge %"
                tip="Probability gap between our projection and what the sportsbook price implies."
                align="right"
                tooltipAlign="right"
                className="px-3 py-2.5"
              />
              <ColumnHeaderTooltip
                label="+EV %"
                tip="Expected return percentage on this price over time. Positive green means favorable value."
                align="right"
                tooltipAlign="right"
                className="px-3 py-2.5"
              />
            </tr>
          </thead>
          <tbody className="divide-y divide-[#23262E]">
            {filtered.slice(0, 75).map((row) => (
              <tr key={row.id} data-testid="props-hit-rate-row" className="hover:bg-[#12141A]">
                <td className="px-3 py-3">
                  <div className="font-semibold text-[#EDE8E0]">{row.name}</div>
                  <div className="mt-1 flex flex-wrap items-center gap-1.5">
                    <span
                      className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${getPositionBadgeClass(row.pos)}`}
                    >
                      {row.pos}
                    </span>
                    <span className="rounded border border-[#23262E] bg-[#12141A] px-1.5 py-0.5 font-mono text-[10px] text-[#8F8A82]">
                      {row.matchup}
                    </span>
                    {row.roleShiftBadge && (
                      <span
                        data-testid="props-situational-badge"
                        className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${roleShiftBadgeClass(row.roleShiftBadge)}`}
                      >
                        {roleShiftBadgeLabel(row.roleShiftBadge)}
                      </span>
                    )}
                  </div>
                  {row.situationalNote && (
                    <div className="mt-1 max-w-xs text-[10px] leading-snug text-[#C4BFB6]">
                      {row.situationalNote}
                    </div>
                  )}
                </td>
                <td className="px-3 py-3">
                  <div className="font-semibold text-[#EDE8E0]">{row.propType}</div>
                  <div className="mt-1 flex items-center gap-1.5">
                    <AffiliateOddsButton
                      bookSlug={row.book.toLowerCase().replace(/[^a-z0-9]/g, "") || "draftkings"}
                      bookName={row.book || "DK"}
                      label={`${row.recommendedSide} ${row.line} (${
                        row.bestOdds !== null ? `${row.bestOdds}` : "No Quote"
                      })`}
                      marketType={row.propType}
                      gameSlug={row.matchup.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}
                      isPartnerActive={false}
                      affiliateSlot="prop-odds-pill"
                      affiliateMarket={row.propType}
                      affiliatePlayer={row.name}
                      affiliateOdds={row.bestOdds ?? ""}
                      className="border-[#FF4D2E]/40 bg-[#FF4D2E]/10 px-2 py-0.5 text-[10px] font-semibold text-[#EDE8E0]"
                    />
                  </div>
                </td>
                <td className="px-3 py-3">
                  <HitRateBar
                    hits={row.l5Hits}
                    games={row.l5Games}
                    rate={row.l5Rate}
                    label="L5"
                  />
                </td>
                <td className="px-3 py-3">
                  <HitRateBar
                    hits={row.l10Hits}
                    games={row.l10Games}
                    rate={row.l10Rate}
                    label="L10"
                  />
                </td>
                <td className="px-3 py-3">
                  <SeasonSvgRing rate={row.seasonRate} />
                </td>
                <td className="px-3 py-3 text-right font-mono text-[#C4BFB6]">
                  {row.lastGameVal !== null ? row.lastGameVal : "-"}
                </td>
                <td className="px-3 py-3 text-right font-mono font-semibold text-signal-soft">
                  {row.propType === "Anytime TD"
                    ? `${(row.modelProjection * 100).toFixed(1)}%`
                    : row.modelProjection.toFixed(1)}
                </td>
                <td className="px-3 py-3 text-right font-mono font-semibold text-[#EDE8E0]">
                  {row.confidence}/100
                </td>
                <td className="px-3 py-3 text-right font-mono text-[#C4BFB6]">
                  {row.edgePct.toFixed(1)}%
                </td>
                <td
                  className={`px-3 py-3 text-right font-mono font-semibold ${
                    row.evPct >= 0 ? "text-verify" : "text-alert"
                  }`}
                >
                  {row.evPct >= 0 ? "+" : ""}
                  {row.evPct.toFixed(1)}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default PropsHitRateBoard;
