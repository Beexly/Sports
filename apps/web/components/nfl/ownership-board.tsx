"use client";

import { useMemo, useState } from "react";
import rawSnapshot from "@/lib/nfl-analytics/ownership-snapshot.json";
import { getPositionBadgeClass } from "@/lib/ui/position-colors";
import type { OwnershipRow, OwnershipSnapshot } from "@/lib/nfl-analytics/types";

const SNAPSHOT = rawSnapshot as OwnershipSnapshot;

type OwnSortKey = "own" | "leverage" | "proj" | "salary";

export function OwnershipBoard({ snapshot = SNAPSHOT }: { snapshot?: OwnershipSnapshot }) {
  const [slateId, setSlateId] = useState<string>(snapshot.slates[0]?.id ?? "157298");
  const [posFilter, setPosFilter] = useState<string>("ALL");
  const [sortBy, setSortBy] = useState<OwnSortKey>("own");
  const [search, setSearch] = useState<string>("");

  const activeSlate = snapshot.slates.find((s) => s.id === slateId) ?? snapshot.slates[0];

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return snapshot.rows
      .filter((r) => {
        if (r.slateId !== slateId) return false;
        if (posFilter !== "ALL" && r.rosterSlot !== posFilter && r.pos !== posFilter) {
          return false;
        }
        if (q && !r.name.toLowerCase().includes(q) && !r.team.toLowerCase().includes(q)) {
          return false;
        }
        return true;
      })
      .sort((a: OwnershipRow, b: OwnershipRow) => {
        if (sortBy === "leverage") return b.leverageScore - a.leverageScore;
        if (sortBy === "proj") return b.projection - a.projection;
        if (sortBy === "salary") return b.salary - a.salary;
        return b.projOwnPct - a.projOwnPct;
      });
  }, [snapshot.rows, slateId, posFilter, sortBy, search]);

  const topChalk = useMemo(
    () => [...filtered].sort((a, b) => b.projOwnPct - a.projOwnPct).slice(0, 8),
    [filtered],
  );
  const maxOwn = Math.max(25, ...topChalk.map((r) => r.projOwnPct));

  return (
    <div className="space-y-6" data-testid="ownership-board">
      <section className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-[#FF4D2E]">
              Week {snapshot.meta.week} Projected Ownership
            </p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-[#EDE8E0]">
              {activeSlate?.label ?? "Classic Main Slate"}
            </h2>
            <p className="mt-1 text-xs text-[#C4BFB6]">
              Salary-tier calibrated field ownership projections across Classic and Showdown
              slates. Actual contest ownership remains blank before kickoff.
            </p>
          </div>
          <span className="rounded-full border border-[#23262E] bg-[#08090C] px-3 py-1 font-mono text-[11px] text-[#C4BFB6]">
            {filtered.length} Rostered Candidates
          </span>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              DraftKings Slate
            </label>
            <select
              aria-label="Slate selector"
              value={slateId}
              onChange={(e) => setSlateId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              {snapshot.slates.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.label} ({s.gameCount}G)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              Position / Slot
            </label>
            <select
              aria-label="Position filter"
              value={posFilter}
              onChange={(e) => setPosFilter(e.target.value)}
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              <option value="ALL">All Positions</option>
              <option value="QB">QB</option>
              <option value="RB">RB</option>
              <option value="WR">WR</option>
              <option value="TE">TE</option>
              <option value="DST">DST</option>
              {activeSlate?.gameType === "Showdown" && <option value="CPT">CPT (1.5x)</option>}
            </select>
          </div>

          <div>
            <label className="block font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              Sort By
            </label>
            <select
              aria-label="Sort ownership"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as OwnSortKey)}
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 font-mono text-xs text-[#EDE8E0] focus:border-[#FF4D2E] focus:outline-none"
            >
              <option value="own">Projected Own %</option>
              <option value="leverage">Leverage Score</option>
              <option value="proj">Projection</option>
              <option value="salary">Salary</option>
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
              className="mt-1 w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 text-xs text-[#EDE8E0] placeholder:text-[#8F8A82] focus:border-[#FF4D2E] focus:outline-none"
            />
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5" data-testid="ownership-chalk-chart">
        <div className="flex items-center justify-between">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-[#FF4D2E]">
              Chalk Concentration
            </p>
            <h3 className="mt-1 font-display text-lg font-semibold text-[#EDE8E0]">
              Top Projected Ownership Leaders
            </h3>
          </div>
          <span className="font-mono text-[11px] text-[#8F8A82]">Scale 0% - {maxOwn.toFixed(0)}%</span>
        </div>

        <svg
          viewBox="0 0 640 220"
          className="mt-4 w-full"
          role="img"
          aria-label="Projected ownership chalk bar chart"
        >
          {topChalk.map((row, idx) => {
            const y = 12 + idx * 25;
            const barW = Math.max(8, (row.projOwnPct / maxOwn) * 340);
            const isHigh = row.projOwnPct >= 22;
            return (
              <g key={`${row.playerId}-${row.rosterSlot}-${idx}`}>
                <text x="0" y={y + 13} fill="#EDE8E0" className="font-mono text-[11px]">
                  {row.name.slice(0, 18)} ({row.rosterSlot})
                </text>
                <rect x="195" y={y + 2} width="340" height="14" rx="4" fill="#191C23" />
                <rect
                  x="195"
                  y={y + 2}
                  width={barW}
                  height="14"
                  rx="4"
                  fill={isHigh ? "#FF4D2E" : "#34D399"}
                />
                <text
                  x={205 + barW}
                  y={y + 13}
                  fill="#C4BFB6"
                  className="font-mono text-[11px] font-semibold"
                >
                  {row.projOwnPct.toFixed(1)}% | {row.team}
                </text>
              </g>
            );
          })}
        </svg>
      </section>

      <section className="overflow-hidden rounded-2xl border border-[#23262E] bg-[#12141A]">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[780px] border-collapse text-left text-xs">
            <thead className="border-b border-[#23262E] bg-[#191C23] font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              <tr>
                <th className="px-4 py-3">Player</th>
                <th className="px-3 py-3">Slot</th>
                <th className="px-3 py-3">Team</th>
                <th className="px-3 py-3 text-right">Salary</th>
                <th className="px-3 py-3 text-right">Proj</th>
                <th className="px-3 py-3 text-right">Val/K</th>
                <th className="px-4 py-3">Proj Own %</th>
                <th className="px-3 py-3 text-right">Actual Own %</th>
                <th className="px-3 py-3 text-right">Leverage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#23262E]">
              {filtered.map((row) => {
                const barPct = Math.min(100, (row.projOwnPct / 40) * 100);
                return (
                  <tr key={`${row.slateId}-${row.playerId}-${row.rosterSlot}`} className="hover:bg-[#191C23]/80">
                    <td className="px-4 py-2.5 font-semibold text-[#EDE8E0]">{row.name}</td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`inline-block rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${getPositionBadgeClass(row.rosterSlot)}`}
                      >
                        {row.rosterSlot}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[#C4BFB6]">
                      {row.team} {row.opp ? `vs ${row.opp}` : ""}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#EDE8E0]">
                      ${row.salary.toLocaleString("en-US")}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono font-semibold text-[#EDE8E0]">
                      {row.projection.toFixed(1)}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#C4BFB6]">
                      {row.valuePerK.toFixed(2)}x
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-24 overflow-hidden rounded-full bg-[#08090C]">
                          <div
                            className={`h-full rounded-full ${
                              row.projOwnPct >= 20 ? "bg-[#FF4D2E]" : "bg-verify"
                            }`}
                            style={{ width: `${barPct}%` }}
                          />
                        </div>
                        <span className="font-mono font-semibold text-[#EDE8E0]">
                          {row.projOwnPct.toFixed(1)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#8F8A82]">
                      {row.actualOwnPct !== null ? `${row.actualOwnPct.toFixed(1)}%` : "Before kickoff"}
                    </td>
                    <td
                      className={`px-3 py-2.5 text-right font-mono font-semibold ${
                        row.leverageScore >= 2.0 ? "text-verify" : "text-[#C4BFB6]"
                      }`}
                    >
                      {row.leverageScore.toFixed(2)}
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

export default OwnershipBoard;
