"use client";

import { useMemo, useState } from "react";
import rawSnapshot from "@/lib/nfl-analytics/snap-counts-snapshot.json";
import { getPositionBadgeClass } from "@/lib/ui/position-colors";
import type {
  SnapCountRow,
  SnapCountsSnapshot,
  SnapWindowKey,
} from "@/lib/nfl-analytics/types";

const SNAPSHOT = rawSnapshot as SnapCountsSnapshot;

type PosFilter = "ALL" | "QB" | "RB" | "WR" | "TE";

export function SnapCountsBoard({
  snapshot = SNAPSHOT,
}: {
  snapshot?: SnapCountsSnapshot;
}) {
  const [windowKey, setWindowKey] = useState<SnapWindowKey>("L4");
  const [slateFilter, setSlateFilter] = useState<string>("ALL");
  const [teamFilter, setTeamFilter] = useState<string>("ALL");
  const [posFilter, setPosFilter] = useState<PosFilter>("ALL");
  const [maxDepth, setMaxDepth] = useState<1 | 2 | 3>(3);
  const [search, setSearch] = useState<string>("");

  const slates = useMemo(() => {
    const set = new Set<string>();
    for (const r of snapshot.rows) {
      for (const s of r.slates) set.add(s);
    }
    return ["ALL", ...Array.from(set).sort()];
  }, [snapshot.rows]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return snapshot.rows
      .filter((r) => {
        if (!r.windows[windowKey]) return false;
        if (slateFilter !== "ALL" && !r.slates.includes(slateFilter)) return false;
        if (teamFilter !== "ALL" && r.team !== teamFilter) return false;
        if (posFilter !== "ALL" && r.pos !== posFilter) return false;
        if (r.depthRank > maxDepth) return false;
        if (q && !r.name.toLowerCase().includes(q) && !r.team.toLowerCase().includes(q)) {
          return false;
        }
        return true;
      })
      .sort((a: SnapCountRow, b: SnapCountRow) => {
        const wa = a.windows[windowKey];
        const wb = b.windows[windowKey];
        return (wb?.snapPct ?? 0) - (wa?.snapPct ?? 0) || (wb?.snaps ?? 0) - (wa?.snaps ?? 0);
      });
  }, [snapshot.rows, windowKey, slateFilter, teamFilter, posFilter, maxDepth, search]);

  return (
    <div className="space-y-6" data-testid="snap-counts-board">
      <section className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-[#FF4D2E]">
              2026 Snap Share &amp; Per-Snap Efficiency
            </p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-[#EDE8E0]">
              Offensive Snap Counts ({windowKey})
            </h2>
            <p className="mt-1 max-w-3xl text-xs text-[#C4BFB6]">
              Joins 2026 NFL snap logs, play-by-play volume, and DraftKings salaries to surface
              trending snap gainers, carries per snap, targets per snap, and fantasy points per
              snap.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              data-testid="snap-counts-total"
              className="rounded-full border border-[#23262E] bg-[#08090C] px-3 py-1 font-mono text-[11px] text-[#C4BFB6]"
            >
              {filtered.length} Players
            </span>
            <div className="inline-flex rounded-xl border border-[#23262E] bg-[#08090C] p-1">
              {snapshot.windows.map((wk) => (
                <button
                  key={wk}
                  type="button"
                  onClick={() => setWindowKey(wk)}
                  className={`rounded-lg px-3 py-1.5 font-mono text-xs font-semibold transition-colors ${
                    windowKey === wk
                      ? "bg-[#FF4D2E] text-white"
                      : "text-[#C4BFB6] hover:text-[#EDE8E0]"
                  }`}
                >
                  {wk}
                </button>
              ))}
            </div>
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
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              {slates.map((s) => (
                <option key={s} value={s}>
                  {s === "ALL" ? "All Games" : s}
                </option>
              ))}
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
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              <option value="ALL">All Teams</option>
              {snapshot.teams.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              Position
            </label>
            <select
              aria-label="Position filter"
              value={posFilter}
              onChange={(e) => setPosFilter(e.target.value as PosFilter)}
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              <option value="ALL">All Positions</option>
              <option value="QB">QB</option>
              <option value="RB">RB</option>
              <option value="WR">WR</option>
              <option value="TE">TE</option>
            </select>
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              Min Depth
            </label>
            <select
              aria-label="Minimum depth rank"
              value={maxDepth}
              onChange={(e) => setMaxDepth(Number(e.target.value) as 1 | 2 | 3)}
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              <option value={3}>Depth 1-3 (All)</option>
              <option value={2}>Depth 1-2</option>
              <option value={1}>Depth 1 (Starters)</option>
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
              placeholder="Player name..."
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-2.5 py-2 text-xs text-[#EDE8E0] placeholder:text-[#8F8A82] focus:border-[#FF4D2E] focus:outline-none"
            />
          </div>
        </div>
      </section>

      <section className="overflow-hidden rounded-2xl border border-[#23262E] bg-[#12141A]">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[960px] border-collapse text-left text-xs">
            <thead className="border-b border-[#23262E] bg-[#191C23] font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              <tr>
                <th className="px-4 py-3">Player</th>
                <th className="px-2 py-3">Pos / Depth</th>
                <th className="px-2 py-3">Team</th>
                <th className="px-2 py-3 text-right">DK Sal</th>
                <th className="px-3 py-3 text-right">Snaps</th>
                <th className="px-3 py-3 text-right">Team Snaps</th>
                <th className="px-3 py-3 text-right">Snap %</th>
                <th className="px-3 py-3 text-right">Net Snap Diff</th>
                <th className="px-3 py-3 text-right">FP/Snap</th>
                <th className="px-3 py-3 text-right">Snap/$</th>
                <th className="px-3 py-3 text-right">Car/Snap</th>
                <th className="px-3 py-3 text-right">Tgt/Snap</th>
                <th className="px-3 py-3 text-right">Rec/Snap</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#23262E]">
              {filtered.slice(0, 90).map((row) => {
                const w = row.windows[windowKey];
                if (!w) return null;
                return (
                  <tr key={row.playerId} className="hover:bg-[#191C23]/80">
                    <td className="px-4 py-2.5 font-semibold text-[#EDE8E0]">{row.name}</td>
                    <td className="px-2 py-2.5">
                      <span
                        className={`inline-block rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${getPositionBadgeClass(row.pos)}`}
                      >
                        {row.pos}
                        {row.depthRank}
                      </span>
                    </td>
                    <td className="px-2 py-2.5 font-mono text-[#C4BFB6]">
                      {row.team} vs {row.opp}
                    </td>
                    <td className="px-2 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {row.dkSalary ? `$${row.dkSalary.toLocaleString("en-US")}` : "-"}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#EDE8E0]">{w.snaps}</td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#8F8A82]">
                      {w.teamSnaps}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono font-semibold text-[#EDE8E0]">
                      {w.snapPct.toFixed(1)}%
                    </td>
                    <td
                      className={`px-3 py-2.5 text-right font-mono font-semibold ${
                        w.netSnapDiff > 2
                          ? "text-verify"
                          : w.netSnapDiff < -2
                            ? "text-alert"
                            : "text-[#C4BFB6]"
                      }`}
                    >
                      {w.netSnapDiff > 0 ? "+" : ""}
                      {w.netSnapDiff.toFixed(1)}%
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#EDE8E0]">
                      {w.fpPerSnap.toFixed(3)}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {w.snapPerThousandSalary !== null ? w.snapPerThousandSalary.toFixed(1) : "-"}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {w.carryPerSnap.toFixed(3)}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {w.targetPerSnap.toFixed(3)}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {w.recPerSnap.toFixed(3)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

export default SnapCountsBoard;
