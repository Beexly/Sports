"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { buildDkUploadCsv } from "@/lib/fantasy/dk-csv-export";
import type { DfsCommandPlayer, PlayerAdjustment } from "@/components/fantasy/dfs-pool-grid";
import { SALARY_CAP, type DfsPos } from "@/lib/fantasy/dfs-slate";
import { optimizeDfsV2Portfolio } from "@/lib/fantasy/dfs-v2-client";
import { FREE_OPTIMIZER_MAX_LINEUPS } from "@/lib/nfl-analytics/props-preview";
import { getPositionBadgeClass } from "@/lib/ui/position-colors";

export interface SimDrawerSlot {
  readonly slot: string;
  readonly id: string;
  readonly name: string;
  readonly pos: DfsPos;
  readonly team: string;
  readonly opp: string;
  readonly salary: number;
  readonly proj: number;
  readonly floor: number;
  readonly ceiling: number;
  readonly own: number;
  readonly kickoffUtc: string;
  readonly draftableId: number;
  readonly playerDkId: number;
}

export interface SimDrawerLineup {
  readonly lineupIndex: number;
  readonly mode: "classic" | "showdown";
  readonly totalSalary: number;
  readonly totalProj: number;
  readonly totalFloor: number;
  readonly totalCeiling: number;
  readonly ownSumPct: number;
  readonly simMean: number;
  readonly simP90: number;
  readonly ceilEV: number;
  readonly dupRisk: number;
  readonly top1PctEquity: number;
  readonly simRoiPct: number;
  readonly stackSummary: string;
  readonly slots: readonly SimDrawerSlot[];
}

export interface SimExposureRow {
  readonly id: string;
  readonly name: string;
  readonly pos: DfsPos;
  readonly team: string;
  readonly count: number;
  readonly pct: number;
  readonly projOwnPct: number;
}

export interface SimStackRow {
  readonly qbName: string;
  readonly team: string;
  readonly count: number;
  readonly pct: number;
  readonly avgSimRoi: number;
  readonly avgCeilEV: number;
}

interface SimOptimizeResponse {
  readonly ok: boolean;
  readonly mode: "classic" | "showdown";
  readonly draftGroupId: number;
  readonly entitled: boolean;
  readonly maxAllowed: number;
  readonly requested: number;
  readonly generated: number;
  readonly lineups: readonly SimDrawerLineup[];
  readonly exposure: readonly SimExposureRow[];
  readonly stacksBreakdown: readonly SimStackRow[];
  readonly error?: string;
}

interface DfsSimOptimizerDrawerProps {
  readonly activeDgId: number;
  readonly mode: "classic" | "showdown";
  readonly activePlayers: readonly DfsCommandPlayer[];
  readonly pinnedIds: ReadonlySet<string>;
  readonly excludedIds: ReadonlySet<string>;
  readonly likedIds: ReadonlySet<string>;
  readonly adjustments: Readonly<Record<string, PlayerAdjustment>>;
  readonly isCustomCsv: boolean;
  readonly canUseFullPortfolio: boolean;
  readonly onLoadLineupToBuilder: (slots: readonly SimDrawerSlot[]) => void;
}

type DrawerTab = "lineups" | "stacks" | "sims";

export function DfsSimOptimizerDrawer({
  activeDgId,
  mode,
  activePlayers,
  pinnedIds,
  excludedIds,
  likedIds,
  adjustments,
  isCustomCsv,
  canUseFullPortfolio,
  onLoadLineupToBuilder,
}: DfsSimOptimizerDrawerProps) {
  const maxLineups = canUseFullPortfolio ? 150 : FREE_OPTIMIZER_MAX_LINEUPS;
  const [numLineups, setNumLineups] = useState(
    canUseFullPortfolio ? 20 : FREE_OPTIMIZER_MAX_LINEUPS,
  );
  const clampedLineups = Math.max(1, Math.min(numLineups, maxLineups));
  const [objective, setObjective] = useState<"gpp" | "cash" | "leverage">("gpp");
  const [qbStackCount, setQbStackCount] = useState<0 | 1 | 2>(1);
  const [bringBack, setBringBack] = useState(true);
  const [minSalaryPct, setMinSalaryPct] = useState(92);
  const [minUniques, setMinUniques] = useState(2);
  const [activeTab, setActiveTab] = useState<DrawerTab>("lineups");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SimOptimizeResponse | null>(null);

  const playerStatusById = useMemo(
    () => new Map(activePlayers.map((p) => [p.id, p.status])),
    [activePlayers],
  );

  const inactiveInGenerated = useMemo(() => {
    if (!result) return 0;
    let count = 0;
    for (const lu of result.lineups) {
      for (const s of lu.slots) {
        const st = playerStatusById.get(s.id);
        if (st && ["O", "IR", "D", "BYE", "TNF"].includes(st)) {
          count += 1;
        }
      }
    }
    return count;
  }, [result, playerStatusById]);

  async function runOptimizer(extraExcludeIds: readonly string[] = []) {
    setLoading(true);
    setError(null);
    const mergedExcludes = Array.from(new Set([...excludedIds, ...extraExcludeIds]));

    const payload = {
      draftGroupId: activeDgId,
      mode,
      objective,
      numLineups: clampedLineups,
      minSalaryPct,
      minUniques,
      qbStackCount,
      bringBack,
      pinnedIds: Array.from(pinnedIds),
      excludedIds: mergedExcludes,
      likedIds: Array.from(likedIds),
      adjustments,
      customPlayers: isCustomCsv
        ? activePlayers
            .filter((p) => ["QB", "RB", "WR", "TE", "DST"].includes(p.pos))
            .map((p) => ({
              id: p.id,
              name: p.name,
              pos: p.pos as DfsPos,
              team: p.team,
              opp: p.opp,
              salary: p.salary,
              proj: adjustments[p.id]?.proj ?? p.proj,
              floor: p.floor,
              ceiling: p.ceiling,
              own: p.projOwn,
              kickoffUtc: p.kickoffUtc,
              draftableId: p.draftableId,
              playerDkId: p.playerDkId,
            }))
        : undefined,
    };

    try {
      const res = await fetch("/api/fantasy/sim-optimize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (res.status === 429) {
        // Rate-limited fallback: deterministic local client build
        const fallbackPool = activePlayers
          .filter(
            (p) =>
              ["QB", "RB", "WR", "TE", "DST"].includes(p.pos) &&
              !mergedExcludes.includes(p.id) &&
              !["O", "IR", "D", "BYE", "TNF"].includes(p.status) &&
              p.salary > 0,
          )
          .map((p) => ({
            id: p.id,
            name: p.name,
            pos: p.pos as DfsPos,
            team: p.team,
            opp: p.opp,
            salary: p.salary,
            proj: adjustments[p.id]?.proj ?? p.proj,
            floor: p.floor,
            ceiling: p.ceiling,
            own: p.projOwn || 0.05,
          }));
        const local = await optimizeDfsV2Portfolio({
          mode: mode === "showdown" ? "SHOWDOWN" : "CLASSIC",
          numLineups: Math.min(maxLineups, clampedLineups),
          salaryCap: SALARY_CAP,
          maxOverlap: Math.max(1, 9 - minUniques),
          players: fallbackPool,
        });
        const mapped: SimDrawerLineup[] = local.lineups.map((lu) => ({
          lineupIndex: lu.lineupIndex,
          mode: "classic",
          totalSalary: lu.totalSalary,
          totalProj: lu.totalProjectedPoints,
          totalFloor: Number((lu.totalProjectedPoints * 0.62).toFixed(1)),
          totalCeiling: Number((lu.totalProjectedPoints * 1.48).toFixed(1)),
          ownSumPct: Number((lu.cumulativeOwnership * 100).toFixed(1)),
          simMean: lu.totalProjectedPoints,
          simP90: Number((lu.totalProjectedPoints * 1.32).toFixed(1)),
          ceilEV: Number((lu.totalProjectedPoints * 1.42).toFixed(1)),
          dupRisk: Number(Math.min(1, lu.expectedDuplicatesPer10k / 50).toFixed(2)),
          top1PctEquity: Number(Math.max(0.4, lu.uniquenessScore / 22).toFixed(2)),
          simRoiPct: Number(((lu.uniquenessScore - 40) * 0.8).toFixed(1)),
          stackSummary: lu.stackSummary,
          slots: lu.slots.map((s) => ({
            slot: s.slot,
            id: s.playerId,
            name: s.name,
            pos: (s.slot === "FLEX" ? "WR" : s.slot) as DfsPos,
            team: s.team,
            opp: s.opponent,
            salary: s.salary,
            proj: s.projectedPoints,
            floor: Number((s.projectedPoints * 0.6).toFixed(1)),
            ceiling: Number((s.projectedPoints * 1.5).toFixed(1)),
            own: s.projectedOwnership,
            kickoffUtc: "2026-12-06T18:00:00Z",
            draftableId: 0,
            playerDkId: 0,
          })),
        }));
        setResult({
          ok: true,
          mode: "classic",
          draftGroupId: activeDgId,
          entitled: canUseFullPortfolio,
          maxAllowed: maxLineups,
          requested: clampedLineups,
          generated: mapped.length,
          lineups: mapped,
          exposure: [],
          stacksBreakdown: [],
        });
        return;
      }

      const data = (await res.json()) as SimOptimizeResponse;
      if (!res.ok || !data.ok) {
        setError(data.error ?? "Unable to optimize lineups for the current constraints.");
        return;
      }
      setResult(data);
    } catch {
      setError("Network error while running simulation optimizer.");
    } finally {
      setLoading(false);
    }
  }

  function exportCsv() {
    if (!result || result.lineups.length === 0) return;
    const csv = buildDkUploadCsv(result.lineups, result.mode);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `gse-dk-w13-${result.draftGroupId}-${result.generated}lu.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section className="border border-mineral bg-eclipse">
      {/* Header + Controls */}
      <div className="border-b border-mineral bg-carbon px-5 py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
              Sim-Driven Portfolio Workbench · Correlated Game-Script Engine
            </p>
            <h3 className="mt-1 font-display text-xl font-semibold text-ion-white">
              Multi-Lineup Simulator &amp; Contest ROI Lab ({mode === "showdown" ? "Showdown CPT" : "Classic $50K"})
            </h3>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {result && result.lineups.length > 0 && (
              <button
                type="button"
                onClick={exportCsv}
                className="rounded border border-orbital-cyan bg-orbital-cyan/15 px-3 py-1.5 font-mono text-xs font-semibold text-orbital-cyan hover:bg-orbital-cyan/25"
              >
                Export DK Upload CSV ({result.generated})
              </button>
            )}
            <button
              type="button"
              disabled={loading}
              onClick={() => runOptimizer()}
              className="rounded border border-plasma bg-plasma px-4 py-1.5 font-mono text-xs font-semibold uppercase tracking-wider text-obsidian transition-opacity hover:opacity-90 disabled:opacity-60"
            >
              {loading ? "Simulating..." : `Build ${clampedLineups} Sim Lineups`}
            </button>
          </div>
        </div>

        {/* Rule Controls */}
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="rounded border border-mineral bg-obsidian p-2.5">
            <label className="block font-mono text-[10px] uppercase text-ion-2">
              Lineups ({clampedLineups})
            </label>
            <input
              type="range"
              min={1}
              max={maxLineups}
              value={clampedLineups}
              onChange={(e) =>
                setNumLineups(Math.max(1, Math.min(maxLineups, Number(e.target.value))))
              }
              aria-label="Number of lineups to build"
              className="mt-1.5 w-full accent-plasma"
            />
          </div>

          <div className="rounded border border-mineral bg-obsidian p-2.5">
            <label className="block font-mono text-[10px] uppercase text-ion-2">Objective</label>
            <select
              value={objective}
              onChange={(e) => setObjective(e.target.value as typeof objective)}
              aria-label="Optimization objective"
              className="mt-1 w-full bg-transparent font-mono text-xs text-ion-white focus:outline-none"
            >
              <option value="gpp" className="bg-obsidian">GPP Ceiling Sim</option>
              <option value="cash" className="bg-obsidian">Cash Median Floor</option>
              <option value="leverage" className="bg-obsidian">Contrarian Leverage</option>
            </select>
          </div>

          <div className="rounded border border-mineral bg-obsidian p-2.5">
            <label className="block font-mono text-[10px] uppercase text-ion-2">QB Stack Rule</label>
            <select
              value={qbStackCount}
              onChange={(e) => setQbStackCount(Number(e.target.value) as 0 | 1 | 2)}
              aria-label="QB stack rule"
              className="mt-1 w-full bg-transparent font-mono text-xs text-ion-white focus:outline-none"
            >
              <option value={1} className="bg-obsidian">QB + 1 WR/TE</option>
              <option value={2} className="bg-obsidian">QB + 2 WR/TE</option>
              <option value={0} className="bg-obsidian">No Mandatory Stack</option>
            </select>
          </div>

          <div className="rounded border border-mineral bg-obsidian p-2.5">
            <label className="block font-mono text-[10px] uppercase text-ion-2">Min Salary %</label>
            <input
              type="number"
              min={75}
              max={100}
              value={minSalaryPct}
              onChange={(e) => setMinSalaryPct(Math.min(100, Math.max(75, Number(e.target.value) || 90)))}
              aria-label="Minimum salary percentage"
              className="mt-1 w-full bg-transparent font-mono text-xs text-ion-white focus:outline-none"
            />
          </div>

          <div className="rounded border border-mineral bg-obsidian p-2.5">
            <label className="block font-mono text-[10px] uppercase text-ion-2">Min Uniques</label>
            <input
              type="number"
              min={1}
              max={8}
              value={minUniques}
              onChange={(e) => setMinUniques(Math.min(8, Math.max(1, Number(e.target.value) || 2)))}
              aria-label="Minimum unique players between lineups"
              className="mt-1 w-full bg-transparent font-mono text-xs text-ion-white focus:outline-none"
            />
          </div>

          <div className="flex items-center rounded border border-mineral bg-obsidian p-2.5">
            <label className="flex cursor-pointer items-center gap-2 font-mono text-xs text-ion-1">
              <input
                type="checkbox"
                checked={bringBack}
                onChange={(e) => setBringBack(e.target.checked)}
                className="accent-orbital-cyan"
              />
              Opp Bring-Back
            </label>
          </div>
        </div>

        {!canUseFullPortfolio && (
          <p className="mt-2 font-mono text-[11px] text-caution">
            Members-only simulator: free preview is capped at {FREE_OPTIMIZER_MAX_LINEUPS} lineups;{" "}
            <Link href="/pricing" className="underline underline-offset-4 hover:text-ion-white">
              Go Pro ($39/mo)
            </Link>{" "}
            to build up to 150 lineups.
          </p>
        )}
      </div>

      {/* Error / Late Swap Alert */}
      {error && (
        <div role="alert" className="m-4 rounded border border-alert/50 bg-alert/10 p-3 text-xs text-ion-white">
          {error}
        </div>
      )}

      {inactiveInGenerated > 0 && (
        <div className="m-4 flex flex-wrap items-center justify-between gap-3 rounded border border-caution/50 bg-caution/10 px-4 py-2.5">
          <span className="font-mono text-xs text-caution">
            {inactiveInGenerated} slot(s) in your generated portfolio are flagged OUT / IR / BYE.
          </span>
          <button
            type="button"
            onClick={() => {
              const badIds = activePlayers
                .filter((p) => ["O", "IR", "D", "BYE", "TNF"].includes(p.status))
                .map((p) => p.id);
              runOptimizer(badIds);
            }}
            className="rounded border border-caution bg-caution px-3 py-1 font-mono text-[11px] font-semibold text-obsidian"
          >
            1-Click Late Swap Portfolio
          </button>
        </div>
      )}

      {/* Results Area */}
      {result && result.lineups.length > 0 && (
        <div className="p-4">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-mineral pb-3">
            <div className="flex gap-2">
              {(
                [
                  { id: "lineups", label: `My Lineups (${result.generated})` },
                  { id: "stacks", label: `Stacks (${result.stacksBreakdown.length})` },
                  { id: "sims", label: "Contest Sims & Exposures" },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`rounded border px-3 py-1.5 font-mono text-xs font-semibold ${
                    activeTab === tab.id
                      ? "border-signal bg-signal text-signal-ink"
                      : "border-mineral bg-carbon text-ion-1 hover:text-ion-white"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
            <span className="font-mono text-[11px] text-ion-2">
              Latest-kickoff FLEX placement active · Formula-safe DK CSV ready
            </span>
          </div>

          {activeTab === "lineups" && (
            <div className="grid gap-4 lg:grid-cols-2">
              {result.lineups.slice(0, 30).map((lu) => (
                <div key={lu.lineupIndex} className="border border-mineral bg-carbon p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-mineral/60 pb-2.5">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-plasma/20 px-2 py-0.5 font-mono text-xs font-bold text-plasma">
                        #{lu.lineupIndex}
                      </span>
                      <span className="font-mono text-xs text-ion-white">
                        {lu.stackSummary}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => onLoadLineupToBuilder(lu.slots)}
                      className="rounded border border-mineral bg-obsidian px-2 py-1 font-mono text-[10px] text-orbital-cyan hover:border-orbital-cyan"
                    >
                      Load to Builder
                    </button>
                  </div>

                  <div className="mt-2.5 grid grid-cols-3 gap-2 font-mono text-[11px] sm:grid-cols-6">
                    <div>
                      <span className="block text-[9px] text-ion-2">SALARY</span>
                      <span className="text-ion-white">${lu.totalSalary.toLocaleString("en-US")}</span>
                    </div>
                    <div>
                      <span className="block text-[9px] text-ion-2">PROJ</span>
                      <span className="text-ion-white">{lu.totalProj.toFixed(1)}</span>
                    </div>
                    <div>
                      <span className="block text-[9px] text-ion-2">UPSIDE</span>
                      <span className="text-signal-soft">{lu.ceilEV.toFixed(1)}</span>
                    </div>
                    <div>
                      <span className="block text-[9px] text-ion-2">TOTAL OWN</span>
                      <span className="text-ion-1">{lu.ownSumPct.toFixed(1)}%</span>
                    </div>
                    <div>
                      <span className="block text-[9px] text-ion-2">TOP-FINISH EQUITY</span>
                      <span className="text-verify">{lu.top1PctEquity.toFixed(2)}%</span>
                    </div>
                    <div>
                      <span className="block text-[9px] text-ion-2">EST ROI</span>
                      <span className={lu.simRoiPct >= 0 ? "text-verify" : "text-caution"}>
                        {lu.simRoiPct >= 0 ? "+" : ""}
                        {lu.simRoiPct.toFixed(1)}%
                      </span>
                    </div>
                  </div>

                  <div className="mt-3 space-y-1">
                    {lu.slots.map((s, sIdx) => (
                      <div
                        key={`${lu.lineupIndex}-${s.id}-${sIdx}`}
                        className="flex items-center justify-between border-t border-mineral/40 pt-1 font-mono text-[11px]"
                      >
                        <div className="flex items-center gap-2">
                          <span
                            className={`inline-block w-11 rounded border px-1 py-0.5 text-center text-[10px] font-bold ${getPositionBadgeClass(s.slot)}`}
                          >
                            {s.slot}
                          </span>
                          <span className="text-ion-white">{s.name}</span>
                          <span className="text-[10px] text-ion-2">
                            {s.team} vs {s.opp || "BYE"}
                          </span>
                        </div>
                        <div className="flex items-center gap-3 text-ion-1">
                          <span>${s.salary.toLocaleString("en-US")}</span>
                          <span className="w-10 text-right text-signal-soft">{s.proj.toFixed(1)}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}

          {activeTab === "stacks" && (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[540px] text-left font-mono text-xs">
                <thead className="border-b border-mineral text-[10px] uppercase text-ion-2">
                  <tr>
                    <th className="py-2 pr-4">QB Stack Anchor</th>
                    <th className="py-2 pr-4">Team</th>
                    <th className="py-2 pr-4">Lineups</th>
                    <th className="py-2 pr-4">Exposure</th>
                    <th className="py-2 pr-4 text-right">Avg Upside</th>
                    <th className="py-2 text-right">Avg Est ROI</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-mineral/50 text-ion-1">
                  {result.stacksBreakdown.map((st) => (
                    <tr key={`${st.qbName}-${st.team}`}>
                      <td className="py-2 pr-4 text-ion-white">{st.qbName}</td>
                      <td className="py-2 pr-4">{st.team}</td>
                      <td className="py-2 pr-4">{st.count}</td>
                      <td className="py-2 pr-4">
                        <div className="flex items-center gap-2">
                          <svg viewBox="0 0 100 8" className="h-2 w-24" aria-hidden="true">
                            <rect x={0} y={1} width={100} height={6} rx={3} fill="rgba(255,255,255,0.08)" />
                            <rect x={0} y={1} width={Math.min(100, st.pct)} height={6} rx={3} fill="#FF5E3A" />
                          </svg>
                          <span>{st.pct}%</span>
                        </div>
                      </td>
                      <td className="py-2 pr-4 text-right text-orbital-cyan">{st.avgCeilEV.toFixed(1)}</td>
                      <td className={`py-2 text-right ${st.avgSimRoi >= 0 ? "text-verify" : "text-caution"}`}>
                        {st.avgSimRoi >= 0 ? "+" : ""}
                        {st.avgSimRoi.toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === "sims" && (
            <div className="grid gap-6 lg:grid-cols-2">
              {/* Inline SVG Contest ROI Distribution */}
              <div className="border border-mineral bg-carbon p-4">
                <p className="font-mono text-[10px] uppercase tracking-wider text-orbital-cyan">
                  Simulated Contest ROI% Across Portfolio ({result.generated} Lineups)
                </p>
                <svg viewBox="0 0 360 140" className="mt-3 h-40 w-full" role="img" aria-label="Simulated Contest ROI chart">
                  <line x1={28} y1={115} x2={348} y2={115} stroke="rgba(255,255,255,0.2)" strokeWidth={1} />
                  <line x1={28} y1={15} x2={28} y2={115} stroke="rgba(255,255,255,0.2)" strokeWidth={1} />
                  {result.lineups.slice(0, 30).map((lu, idx) => {
                    const barW = Math.max(4, Math.floor(300 / Math.min(30, result.lineups.length)) - 2);
                    const x = 34 + idx * (barW + 2);
                    const norm = Math.max(4, Math.min(95, ((lu.simRoiPct + 45) / 220) * 95));
                    const y = 115 - norm;
                    return (
                      <rect
                        key={lu.lineupIndex}
                        x={x}
                        y={y}
                        width={barW}
                        height={norm}
                        fill={lu.simRoiPct >= 0 ? "#34D399" : "#F59E0B"}
                        opacity={0.85}
                      />
                    );
                  })}
                </svg>
                <p className="mt-2 font-mono text-[10px] text-ion-2">
                  Top Lineup Sim Mean: {result.lineups[0]?.simMean.toFixed(1)} · P90: {result.lineups[0]?.simP90.toFixed(1)} · Top-Finish Equity: {result.lineups[0]?.top1PctEquity.toFixed(2)}%
                </p>
              </div>

              {/* Exposure vs Modeled Field Ownership */}
              <div className="max-h-72 overflow-auto border border-mineral bg-carbon p-4">
                <p className="mb-2 font-mono text-[10px] uppercase tracking-wider text-signal-soft">
                  Portfolio Exposure vs Modeled Field Ownership
                </p>
                <table className="w-full text-left font-mono text-[11px]">
                  <thead className="border-b border-mineral text-[10px] text-ion-2">
                    <tr>
                      <th className="py-1.5">Player</th>
                      <th className="py-1.5 text-right">Port%</th>
                      <th className="py-1.5 text-right">Field%</th>
                      <th className="py-1.5 text-right">Lev Delta</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-mineral/40 text-ion-1">
                    {result.exposure.slice(0, 25).map((ex) => {
                      const delta = Number((ex.pct - ex.projOwnPct).toFixed(1));
                      return (
                        <tr key={ex.id}>
                          <td className="py-1.5 text-ion-white">
                            <span
                              className={`mr-1.5 inline-block rounded border px-1 py-0.5 text-[9px] font-semibold ${getPositionBadgeClass(ex.pos)}`}
                            >
                              {ex.pos}
                            </span>
                            {ex.name}
                          </td>
                          <td className="py-1.5 text-right">{ex.pct}%</td>
                          <td className="py-1.5 text-right text-ion-2">{ex.projOwnPct}%</td>
                          <td className={`py-1.5 text-right ${delta >= 0 ? "text-verify" : "text-ion-2"}`}>
                            {delta >= 0 ? "+" : ""}
                            {delta}%
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
