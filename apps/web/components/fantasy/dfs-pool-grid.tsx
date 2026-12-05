"use client";

import React, { useCallback, useMemo, useState } from "react";
import { ColumnHeaderTooltip } from "@/components/ui/column-header-tooltip";
import { getPositionBadgeClass } from "@/lib/ui/position-colors";

export type PoolSortKey = "value" | "proj" | "ceiling" | "own" | "leverage" | "salary";
export type ColumnPreset = "full" | "compact" | "matchup";

export interface DfsCommandPlayer {
  readonly id: string;
  readonly playerId: number;
  readonly playerDkId: number;
  readonly draftableId: number;
  readonly draftableByDg: Readonly<
    Record<
      string,
      {
        readonly draftableId?: number;
        readonly salary?: number;
        readonly cptDraftableId?: number;
        readonly cptSalary?: number;
      }
    >
  >;
  readonly name: string;
  readonly pos: "QB" | "RB" | "WR" | "TE" | "DST" | "K";
  readonly team: string;
  readonly opp: string;
  readonly salary: number;
  readonly showdownSalary: number;
  readonly cptSalary: number;
  readonly slateIds: readonly number[];
  readonly status: string;
  readonly isStarter: boolean;
  readonly depthRole: string;
  readonly kickoffUtc: string;
  readonly impliedPts: number;
  readonly oppImpliedPts: number;
  readonly gameTotal: number;
  readonly vsPosRank: number;
  readonly matchupTags: readonly string[];
  readonly fppg: number;
  readonly formL4: number | null;
  readonly formSzn: number | null;
  readonly snapPct: number | null;
  readonly proj: number;
  readonly floor: number;
  readonly median: number;
  readonly p85: number;
  readonly p95: number;
  readonly ceiling: number;
  readonly projOwn: number;
  readonly leverage: number;
}

export interface PlayerAdjustment {
  readonly proj?: number;
  readonly minExp?: number;
  readonly maxExp?: number;
}

interface DfsPoolGridProps {
  readonly players: readonly DfsCommandPlayer[];
  readonly activeDgId: number;
  readonly mode: "classic" | "showdown";
  readonly activeSlotFilter: string | null;
  readonly onClearSlotFilter: () => void;
  readonly selectedGameTeam: string | null;
  readonly selectedIds: ReadonlySet<string>;
  readonly pinnedIds: ReadonlySet<string>;
  readonly excludedIds: ReadonlySet<string>;
  readonly likedIds: ReadonlySet<string>;
  readonly adjustments: Readonly<Record<string, PlayerAdjustment>>;
  readonly onToggleLineupPlayer: (player: DfsCommandPlayer) => void;
  readonly onTogglePin: (id: string) => void;
  readonly onToggleExclude: (id: string) => void;
  readonly onToggleLike: (id: string) => void;
  readonly onUpdateAdjustment: (id: string, patch: PlayerAdjustment) => void;
}

const POS_TABS = ["ALL", "QB", "RB", "WR", "TE", "FLEX", "DST"] as const;

function StatusBadge({ status }: { readonly status: string }) {
  const s = status.toUpperCase();
  const tone =
    s === "S"
      ? "border-verify/40 bg-verify/15 text-verify"
      : s === "Q"
        ? "border-caution/40 bg-caution/15 text-caution"
        : "border-alert/50 bg-alert/15 text-alert";
  const label = s === "Q" ? "QUE" : s === "O" ? "OUT" : s;
  return (
    <span className={`inline-flex items-center rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${tone}`}>
      {label}
    </span>
  );
}

function FloorCeilingBar({
  floor,
  median,
  p85,
  ceiling,
}: {
  readonly floor: number;
  readonly median: number;
  readonly p85: number;
  readonly ceiling: number;
}) {
  const maxScale = Math.max(ceiling, 45);
  const pct = (v: number) => Math.max(2, Math.min(98, (v / maxScale) * 100));
  const fX = pct(floor);
  const mX = pct(median);
  const pX = pct(p85);
  const cX = pct(ceiling);
  return (
    <div className="min-w-[104px]" title={`Floor ${floor} | Med ${median} | P85 ${p85} | Ceil ${ceiling}`}>
      <svg viewBox="0 0 100 14" className="h-3.5 w-full overflow-visible" aria-hidden="true">
        <line x1={2} y1={7} x2={98} y2={7} stroke="rgba(255,255,255,0.12)" strokeWidth={2} strokeLinecap="round" />
        <line x1={fX} y1={7} x2={cX} y2={7} stroke="#22D3EE" strokeWidth={2.5} strokeLinecap="round" opacity={0.7} />
        <line x1={mX} y1={7} x2={pX} y2={7} stroke="#FF5E3A" strokeWidth={3.5} strokeLinecap="round" />
        <circle cx={mX} cy={7} r={2.3} fill="#FFFFFF" />
        <circle cx={cX} cy={7} r={1.8} fill="#34D399" />
      </svg>
      <div className="flex justify-between font-mono text-[9px] text-ion-2">
        <span>{floor.toFixed(0)}</span>
        <span className="text-ion-white">{median.toFixed(1)}</span>
        <span className="text-verify">{ceiling.toFixed(0)}</span>
      </div>
    </div>
  );
}

export function DfsPoolGrid({
  players,
  activeDgId,
  mode,
  activeSlotFilter,
  onClearSlotFilter,
  selectedGameTeam,
  selectedIds,
  pinnedIds,
  excludedIds,
  likedIds,
  adjustments,
  onToggleLineupPlayer,
  onTogglePin,
  onToggleExclude,
  onToggleLike,
  onUpdateAdjustment,
}: DfsPoolGridProps) {
  const [search, setSearch] = useState("");
  const [posTab, setPosTab] = useState<(typeof POS_TABS)[number]>("ALL");
  const [selectedTeams, setSelectedTeams] = useState<Set<string>>(new Set());
  const [showTeamChips, setShowTeamChips] = useState(false);
  const [salaryTier, setSalaryTier] = useState<"all" | "value" | "mid" | "stud">("all");
  const [sortBy, setSortBy] = useState<PoolSortKey>("proj");
  const [preset, setPreset] = useState<ColumnPreset>("compact");
  const [hideInactive, setHideInactive] = useState(false);

  const effectivePos = activeSlotFilter ?? posTab;

  const teamsAvailable = useMemo(
    () => Array.from(new Set(players.map((p) => p.team).filter(Boolean))).sort(),
    [players],
  );

  const getEffectiveSalary = useCallback(
    (p: DfsCommandPlayer): number => {
      const dgEntry = p.draftableByDg[String(activeDgId)];
      if (mode === "showdown") {
        if (activeSlotFilter === "CPT") {
          return dgEntry?.cptSalary ?? p.cptSalary;
        }
        return dgEntry?.salary ?? p.showdownSalary ?? p.salary;
      }
      return dgEntry?.salary ?? p.salary;
    },
    [activeDgId, mode, activeSlotFilter],
  );

  const getEffectiveProj = useCallback(
    (p: DfsCommandPlayer): number => {
      const custom = adjustments[p.id]?.proj;
      const base = custom !== undefined ? custom : p.proj;
      return activeSlotFilter === "CPT" && mode === "showdown" ? Number((base * 1.5).toFixed(1)) : base;
    },
    [adjustments, activeSlotFilter, mode],
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = players.filter((p) => {
      if (hideInactive && ["O", "IR", "D", "BYE", "TNF"].includes(p.status)) return false;
      if (selectedGameTeam && p.team !== selectedGameTeam && p.opp !== selectedGameTeam) {
        return false;
      }
      if (selectedTeams.size > 0 && !selectedTeams.has(p.team)) return false;
      if (q && !p.name.toLowerCase().includes(q) && !p.team.toLowerCase().includes(q)) {
        return false;
      }
      if (effectivePos === "FLEX") {
        if (p.pos !== "RB" && p.pos !== "WR" && p.pos !== "TE") return false;
      } else if (effectivePos !== "ALL" && effectivePos !== "CPT" && effectivePos !== "UTIL") {
        if (p.pos !== effectivePos) return false;
      }

      const sal = getEffectiveSalary(p);
      if (salaryTier === "value" && sal > 4800) return false;
      if (salaryTier === "mid" && (sal < 4800 || sal > 7000)) return false;
      if (salaryTier === "stud" && sal < 7000) return false;
      return true;
    });

    const sorted = [...list].sort((a, b) => {
      const salA = getEffectiveSalary(a);
      const salB = getEffectiveSalary(b);
      const projA = getEffectiveProj(a);
      const projB = getEffectiveProj(b);
      const valA = salA > 0 ? projA / (salA / 1000) : 0;
      const valB = salB > 0 ? projB / (salB / 1000) : 0;

      if (sortBy === "salary") return salB - salA || projB - projA;
      if (sortBy === "value") return valB - valA || projB - projA;
      if (sortBy === "ceiling") return b.ceiling - a.ceiling || projB - projA;
      if (sortBy === "own") return b.projOwn - a.projOwn || projB - projA;
      if (sortBy === "leverage") return b.leverage - a.leverage || projB - projA;
      return projB - projA || salB - salA;
    });

    return sorted;
  }, [
    players,
    search,
    hideInactive,
    selectedGameTeam,
    selectedTeams,
    effectivePos,
    salaryTier,
    sortBy,
    getEffectiveSalary,
    getEffectiveProj,
  ]);

  const toggleTeamChip = (tm: string) => {
    setSelectedTeams((prev) => {
      const next = new Set(prev);
      if (next.has(tm)) next.delete(tm);
      else next.add(tm);
      return next;
    });
  };

  return (
    <div className="border border-mineral bg-eclipse">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-mineral bg-carbon px-4 py-3">
        <div className="flex flex-wrap items-center gap-1.5">
          {POS_TABS.map((tab) => {
            const active = effectivePos === tab;
            return (
              <button
                key={tab}
                type="button"
                onClick={() => {
                  onClearSlotFilter();
                  setPosTab(tab);
                }}
                className={`rounded border px-2.5 py-1 font-mono text-[11px] font-semibold transition-colors ${
                  active
                    ? "border-plasma bg-plasma text-obsidian"
                    : "border-mineral bg-obsidian text-ion-1 hover:border-ion-2"
                }`}
              >
                {tab}
              </button>
            );
          })}
          {activeSlotFilter && (
            <button
              type="button"
              onClick={onClearSlotFilter}
              className="ml-1 rounded border border-orbital-cyan/50 bg-orbital-cyan/15 px-2 py-1 font-mono text-[10px] text-orbital-cyan"
            >
              Slot: {activeSlotFilter} x
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search player or team..."
            aria-label="Search player pool"
            className="w-44 rounded border border-mineral bg-obsidian px-2.5 py-1 text-xs text-ion-white placeholder:text-ion-2 focus:border-plasma focus:outline-none"
          />
          <select
            value={salaryTier}
            onChange={(e) => setSalaryTier(e.target.value as typeof salaryTier)}
            aria-label="Filter by salary tier"
            className="rounded border border-mineral bg-obsidian px-2 py-1 font-mono text-[11px] text-ion-1 focus:border-plasma focus:outline-none"
          >
            <option value="all">Salary: All</option>
            <option value="value">Value (&lt;$4.8K)</option>
            <option value="mid">Mid ($4.8K-$7.0K)</option>
            <option value="stud">Stud ($7.0K+)</option>
          </select>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as PoolSortKey)}
            aria-label="Sort player pool"
            className="rounded border border-mineral bg-obsidian px-2 py-1 font-mono text-[11px] text-ion-1 focus:border-plasma focus:outline-none"
          >
            <option value="proj">Sort: Projection</option>
            <option value="value">Sort: Value (Pts/$1K)</option>
            <option value="ceiling">Sort: Ceiling</option>
            <option value="own">Sort: Proj Own%</option>
            <option value="leverage">Sort: Leverage</option>
            <option value="salary">Sort: Salary</option>
          </select>
          <select
            value={preset}
            onChange={(e) => setPreset(e.target.value as ColumnPreset)}
            aria-label="Columns preset"
            className="rounded border border-mineral bg-obsidian px-2 py-1 font-mono text-[11px] text-ion-1 focus:border-plasma focus:outline-none"
          >
            <option value="compact">View: Simple (Recommended)</option>
            <option value="matchup">View: Matchup Details</option>
            <option value="full">View: All 15 Columns (Pro)</option>
          </select>
          <button
            type="button"
            onClick={() => setShowTeamChips((s) => !s)}
            className={`rounded border px-2 py-1 font-mono text-[11px] ${
              selectedTeams.size > 0
                ? "border-orbital-cyan bg-orbital-cyan/15 text-orbital-cyan"
                : "border-mineral bg-obsidian text-ion-2 hover:text-ion-white"
            }`}
          >
            Teams {selectedTeams.size > 0 ? `(${selectedTeams.size})` : ""}
          </button>
          <label className="flex cursor-pointer items-center gap-1.5 font-mono text-[10px] text-ion-2">
            <input
              type="checkbox"
              checked={hideInactive}
              onChange={(e) => setHideInactive(e.target.checked)}
              className="accent-plasma"
            />
            Active Only
          </label>
        </div>
      </div>

      {/* Expandable Team Multi-Select Chips */}
      {showTeamChips && (
        <div className="flex flex-wrap items-center gap-1.5 border-b border-mineral bg-obsidian px-4 py-2.5">
          {teamsAvailable.map((tm) => {
            const on = selectedTeams.has(tm);
            return (
              <button
                key={tm}
                type="button"
                onClick={() => toggleTeamChip(tm)}
                className={`rounded border px-2 py-0.5 font-mono text-[10px] ${
                  on
                    ? "border-orbital-cyan bg-orbital-cyan text-obsidian font-semibold"
                    : "border-mineral bg-carbon text-ion-2 hover:text-ion-white"
                }`}
              >
                {tm}
              </button>
            );
          })}
          {selectedTeams.size > 0 && (
            <button
              type="button"
              onClick={() => setSelectedTeams(new Set())}
              className="ml-2 font-mono text-[10px] text-plasma underline"
            >
              Clear Teams
            </button>
          )}
        </div>
      )}

      {/* Plain-English column hint bar */}
      <div className="border-b border-mineral/60 bg-obsidian/60 px-4 py-2 text-[11px] text-ion-2">
        Hover or focus any underlined column header for a plain-English explanation. Switch to{" "}
        <span className="text-ion-white">All 15 Columns</span> above for Min/Max exposure controls.
      </div>

      {/* High-Signal Grid Table */}
      <div className="max-h-[560px] min-h-[240px] overflow-auto">
        <table className={`w-full border-collapse text-left text-xs ${preset === "compact" ? "min-w-[680px]" : "min-w-[860px]"}`}>
          <thead className="sticky top-0 z-20 border-b border-mineral bg-carbon font-mono text-[10px] uppercase tracking-wider text-ion-2">
            <tr>
              <ColumnHeaderTooltip
                label="Act"
                tip="Add (+) or remove (-) this player in your lineup builder."
                tooltipAlign="left"
                className="px-2.5 py-2"
              />
              <ColumnHeaderTooltip
                label="Rules"
                tip="Pin a player to include them in every lineup, or Exclude them so they stay out of your builds."
                tooltipAlign="left"
                className="px-2.5 py-2"
              />
              <ColumnHeaderTooltip
                label="Player"
                tip="Player name, position, team, and injury status (QUE = Questionable)."
                tooltipAlign="left"
                className="px-2.5 py-2"
              />
              <ColumnHeaderTooltip
                label="Opp"
                tip="Opponent this week. An @ sign means the player is on the road."
                className="px-2 py-2"
              />
              <ColumnHeaderTooltip
                label="Salary"
                tip="DraftKings salary cap cost out of $50,000. Click any salary number to edit it."
                align="right"
                className="px-2 py-2"
              />
              <ColumnHeaderTooltip
                label="FPTS"
                tip="Projected DraftKings fantasy points for this week. Click any projection to enter your own number."
                align="right"
                className="px-2 py-2"
              />
              <ColumnHeaderTooltip
                label="Val"
                tip="Value (fantasy points per $1,000 of salary). Above 3.0x is strong salary-cap value."
                align="right"
                className="px-2 py-2"
              />
              {preset !== "compact" && (
                <ColumnHeaderTooltip
                  label="Floor - Ceil"
                  tip="Safe low-end score (Floor) vs. breakout upside score (Ceiling) across simulated games."
                  className="px-2.5 py-2"
                />
              )}
              <ColumnHeaderTooltip
                label="Own%"
                tip="Projected Ownership: estimated % of contest lineups picking this player. Lower Own% means less competition if they go off."
                align="right"
                tooltipAlign={preset === "compact" ? "right" : "center"}
                className="px-2 py-2"
              />
              <ColumnHeaderTooltip
                label="Lev"
                tip="Leverage: breakout upside compared to popularity. Positive green means strong upside at lower ownership."
                align="right"
                tooltipAlign={preset === "compact" ? "right" : "center"}
                className="px-2 py-2"
              />
              {preset !== "compact" && (
                <>
                  <ColumnHeaderTooltip
                    label="Imp"
                    tip="Implied Team Total: points sportsbooks expect this team to score. Higher totals mean more touchdown chances."
                    align="right"
                    className="px-2 py-2"
                  />
                  <ColumnHeaderTooltip
                    label="vsPos"
                    tip="Defense vs. Position rank: #1 is the toughest matchup, #32 is the easiest defense to score against."
                    align="center"
                    tooltipAlign={preset === "matchup" ? "right" : "center"}
                    className="px-2 py-2"
                  />
                  <ColumnHeaderTooltip
                    label="Matchup"
                    tip="Quick game-environment tags like shootout pace, high team total, or strong salary value."
                    tooltipAlign={preset === "matchup" ? "right" : "center"}
                    className="px-2.5 py-2"
                  />
                </>
              )}
              {preset === "full" && (
                <>
                  <ColumnHeaderTooltip
                    label="Min%"
                    tip="Minimum Exposure: lowest % of your multi-entry lineups this player must appear in."
                    align="right"
                    tooltipAlign="right"
                    className="px-2 py-2"
                  />
                  <ColumnHeaderTooltip
                    label="Max%"
                    tip="Maximum Exposure: highest % of your multi-entry lineups this player is allowed to appear in."
                    align="right"
                    tooltipAlign="right"
                    className="px-2 py-2"
                  />
                </>
              )}
            </tr>
          </thead>
          <tbody className="divide-y divide-mineral/50 text-ion-1">
            {filtered.slice(0, 200).map((p) => {
              const sal = getEffectiveSalary(p);
              const proj = getEffectiveProj(p);
              const val = sal > 0 ? proj / (sal / 1000) : 0;
              const inLineup = selectedIds.has(p.id);
              const isPinned = pinnedIds.has(p.id);
              const isExcluded = excludedIds.has(p.id);
              const isLiked = likedIds.has(p.id);
              const adj = adjustments[p.id];
              const isInactive = ["O", "IR", "D", "BYE", "TNF"].includes(p.status);
              const vsClass =
                p.vsPosRank >= 22
                  ? "text-verify"
                  : p.vsPosRank <= 10
                    ? "text-alert"
                    : "text-ion-2";

              return (
                <tr
                  key={p.id}
                  className={`transition-colors hover:bg-white/[0.03] ${
                    isExcluded ? "opacity-45" : ""
                  } ${inLineup ? "bg-plasma/[0.08]" : ""}`}
                >
                  <td className="px-2.5 py-2">
                    <button
                      type="button"
                      disabled={sal <= 0}
                      onClick={() => onToggleLineupPlayer(p)}
                      className={`h-6 w-6 rounded border font-mono text-xs font-bold transition-colors disabled:opacity-30 ${
                        inLineup
                          ? "border-plasma bg-plasma text-obsidian"
                          : "border-mineral bg-obsidian text-orbital-cyan hover:border-orbital-cyan"
                      }`}
                      title={inLineup ? "Remove from lineup" : "Add to lineup"}
                    >
                      {inLineup ? "-" : "+"}
                    </button>
                  </td>
                  <td className="px-2.5 py-2">
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => onTogglePin(p.id)}
                        title="Pin player into every optimized lineup"
                        className={`rounded border px-1.5 py-0.5 font-mono text-[9px] font-semibold ${
                          isPinned
                            ? "border-verify bg-verify text-obsidian"
                            : "border-mineral bg-obsidian text-ion-2 hover:text-ion-white"
                        }`}
                      >
                        PIN
                      </button>
                      <button
                        type="button"
                        onClick={() => onToggleExclude(p.id)}
                        title="Exclude player from optimizer pool"
                        className={`rounded border px-1.5 py-0.5 font-mono text-[9px] font-semibold ${
                          isExcluded
                            ? "border-alert bg-alert text-obsidian"
                            : "border-mineral bg-obsidian text-ion-2 hover:text-ion-white"
                        }`}
                      >
                        EXC
                      </button>
                      <button
                        type="button"
                        onClick={() => onToggleLike(p.id)}
                        title="Boost player weight (+12%)"
                        className={`rounded border px-1.5 py-0.5 font-mono text-[9px] font-semibold ${
                          isLiked
                            ? "border-signal bg-signal text-signal-ink"
                            : "border-mineral bg-obsidian text-ion-2 hover:text-ion-white"
                        }`}
                      >
                        LIKE
                      </button>
                    </div>
                  </td>
                  <td className="px-2.5 py-2">
                    <div className="flex items-center gap-1.5">
                      <StatusBadge status={p.status} />
                      <span
                        className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${getPositionBadgeClass(p.pos)}`}
                      >
                        {p.depthRole || p.pos}
                      </span>
                      <span className={`font-medium ${isInactive ? "line-through text-ion-2" : "text-ion-white"}`}>
                        {p.name}
                      </span>
                    </div>
                    <div className="mt-0.5 font-mono text-[10px] text-ion-2">
                      {p.team}
                      {p.snapPct !== null ? ` · ${p.snapPct.toFixed(0)}% snaps` : ""}
                      {p.formL4 !== null ? ` · L4 ${p.formL4.toFixed(1)}` : ""}
                    </div>
                  </td>
                  <td className="px-2 py-2 font-mono text-[11px] text-ion-1">
                    {p.opp || "-"}
                  </td>
                  <td className="px-2 py-2 text-right font-mono text-ion-white">
                    {sal > 0 ? `$${sal.toLocaleString("en-US")}` : "-"}
                  </td>
                  <td className="px-2 py-2 text-right">
                    <input
                      type="number"
                      step="0.5"
                      min="0"
                      max="80"
                      aria-label={`Projected points for ${p.name}`}
                      value={adj?.proj ?? p.proj}
                      onChange={(e) => {
                        const v = Number.parseFloat(e.target.value);
                        onUpdateAdjustment(p.id, {
                          ...adj,
                          proj: Number.isFinite(v) ? Math.max(0, v) : 0,
                        });
                      }}
                      className="w-14 rounded border border-mineral/70 bg-obsidian px-1.5 py-0.5 text-right font-mono text-xs text-signal-soft focus:border-signal focus:outline-none"
                    />
                  </td>
                  <td className="px-2 py-2 text-right font-mono text-[11px] text-signal-soft">
                    {val > 0 ? `${val.toFixed(2)}x` : "-"}
                  </td>
                  {preset !== "compact" && (
                    <td className="px-2.5 py-2">
                      <FloorCeilingBar
                        floor={p.floor}
                        median={p.median}
                        p85={p.p85}
                        ceiling={p.ceiling}
                      />
                    </td>
                  )}
                  <td className="px-2 py-2 text-right font-mono text-[11px]">
                    {(p.projOwn * 100).toFixed(1)}%
                  </td>
                  <td className="px-2 py-2 text-right font-mono text-[11px] text-verify">
                    {p.leverage.toFixed(1)}
                  </td>
                  {preset !== "compact" && (
                    <>
                      <td className="px-2 py-2 text-right font-mono text-[11px]">
                        {p.impliedPts > 0 ? p.impliedPts.toFixed(1) : "--"}
                      </td>
                      <td className={`px-2 py-2 text-center font-mono text-[11px] font-semibold ${vsClass}`}>
                        {p.vsPosRank}
                      </td>
                      <td className="px-2.5 py-2">
                        <div className="flex flex-wrap gap-1">
                          {p.matchupTags.slice(0, 3).map((tag) => (
                            <span
                              key={tag}
                              className="rounded border border-mineral bg-carbon px-1.5 py-0.5 font-mono text-[9px] text-ion-1"
                            >
                              {tag}
                            </span>
                          ))}
                        </div>
                      </td>
                    </>
                  )}
                  {preset === "full" && (
                    <>
                      <td className="px-2 py-2 text-right">
                        <input
                          type="number"
                          min="0"
                          max="100"
                          step="5"
                          placeholder="0"
                          aria-label={`Min exposure % for ${p.name}`}
                          value={adj?.minExp ?? ""}
                          onChange={(e) => {
                            const v = Number.parseFloat(e.target.value);
                            onUpdateAdjustment(p.id, {
                              ...adj,
                              minExp: Number.isFinite(v) ? Math.min(100, Math.max(0, v)) : undefined,
                            });
                          }}
                          className="w-12 rounded border border-mineral/70 bg-obsidian px-1 py-0.5 text-right font-mono text-[11px] text-ion-1 focus:border-plasma focus:outline-none"
                        />
                      </td>
                      <td className="px-2 py-2 text-right">
                        <input
                          type="number"
                          min="0"
                          max="100"
                          step="5"
                          placeholder="100"
                          aria-label={`Max exposure % for ${p.name}`}
                          value={adj?.maxExp ?? ""}
                          onChange={(e) => {
                            const v = Number.parseFloat(e.target.value);
                            onUpdateAdjustment(p.id, {
                              ...adj,
                              maxExp: Number.isFinite(v) ? Math.min(100, Math.max(0, v)) : undefined,
                            });
                          }}
                          className="w-12 rounded border border-mineral/70 bg-obsidian px-1 py-0.5 text-right font-mono text-[11px] text-ion-1 focus:border-plasma focus:outline-none"
                        />
                      </td>
                    </>
                  )}
                </tr>
              );
            })}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={15} className="px-4 py-8 text-center text-sm text-ion-2">
                  No players match the current slate, position, or team filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-mineral bg-carbon px-4 py-2 font-mono text-[10px] text-ion-2">
        <span>
          Showing {Math.min(200, filtered.length)} of {filtered.length} matching players
        </span>
        <span>
          Modeled Own% uses QRE salary/value band calibration · Inline FPTS &amp; Min/Max Exp feed directly into Sim Optimizer
        </span>
      </div>
    </div>
  );
}
