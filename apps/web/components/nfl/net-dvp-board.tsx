"use client";

import { useMemo, useState } from "react";
import rawSnapshot from "@/lib/nfl-analytics/net-dvp-snapshot.json";
import type { DvpDepthRole, NetDvpSnapshot, NetDvpTeamRow } from "@/lib/nfl-analytics/types";

const SNAPSHOT = rawSnapshot as NetDvpSnapshot;

type DvpMode = "net" | "raw";

function rankHeatClass(rank: number): string {
  if (rank >= 24) return "bg-emerald-500/15 text-emerald-300 border-emerald-500/35";
  if (rank <= 9) return "bg-rose-500/15 text-rose-300 border-rose-500/35";
  return "bg-[#191C23] text-[#EDE8E0] border-[#23262E]";
}

export function NetDvpBoard({ snapshot = SNAPSHOT }: { snapshot?: NetDvpSnapshot }) {
  const [role, setRole] = useState<DvpDepthRole>("WR1");
  const [mode, setMode] = useState<DvpMode>("net");
  const [search, setSearch] = useState<string>("");

  const roleRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return snapshot.rows
      .filter((r) => {
        if (r.posDepth !== role) return false;
        if (
          q &&
          !r.team.toLowerCase().includes(q) &&
          !(r.nextOpponent ?? "").toLowerCase().includes(q)
        ) {
          return false;
        }
        return true;
      })
      .sort((a: NetDvpTeamRow, b: NetDvpTeamRow) =>
        mode === "net" ? b.netRank - a.netRank : b.rawRank - a.rawRank,
      );
  }, [snapshot.rows, role, mode, search]);

  const chartRows = useMemo(() => {
    return [...snapshot.rows]
      .filter((r) => r.posDepth === role)
      .sort((a, b) => (mode === "net" ? a.netRank - b.netRank : a.rawRank - b.rawRank));
  }, [snapshot.rows, role, mode]);

  const maxAbs = Math.max(
    1,
    ...chartRows.map((r) =>
      mode === "net" ? Math.abs(r.netFpDiffPerGame) : r.rawFpAllowedPerGame,
    ),
  );

  return (
    <div className="space-y-6" data-testid="net-dvp-board">
      <section className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-[#FF4D2E]">
              2026 Opponent-Adjusted Defense vs. Position Depth
            </p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-[#EDE8E0]">
              {mode === "net" ? "Net DvP (vs. Opponent Baseline)" : "Raw DvP (FP/G Allowed)"} -{" "}
              {role}
            </h2>
            <p className="mt-1 max-w-3xl text-xs text-[#C4BFB6]">
              Ranks all 32 NFL defenses by granular depth role ({snapshot.positions.join(", ")}).
              Rank 1 = toughest defense (holds opponents furthest below baseline); Rank 32 = softest
              matchup.
            </p>
          </div>

          <div className="inline-flex rounded-xl border border-[#23262E] bg-[#08090C] p-1">
            <button
              type="button"
              onClick={() => setMode("net")}
              className={`rounded-lg px-3 py-1.5 font-mono text-xs font-semibold transition-colors ${
                mode === "net" ? "bg-[#FF4D2E] text-white" : "text-[#C4BFB6] hover:text-[#EDE8E0]"
              }`}
            >
              Net DvP
            </button>
            <button
              type="button"
              onClick={() => setMode("raw")}
              className={`rounded-lg px-3 py-1.5 font-mono text-xs font-semibold transition-colors ${
                mode === "raw" ? "bg-[#FF4D2E] text-white" : "text-[#C4BFB6] hover:text-[#EDE8E0]"
              }`}
            >
              Raw DvP
            </button>
          </div>
        </div>

        <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2" role="tablist" aria-label="Depth Role Tabs">
            {snapshot.positions.map((pos) => (
              <button
                key={pos}
                type="button"
                role="tab"
                aria-selected={role === pos}
                onClick={() => setRole(pos)}
                className={`rounded-lg border px-3 py-1.5 font-mono text-xs font-semibold transition-colors ${
                  role === pos
                    ? "border-[#FF4D2E] bg-[#FF4D2E] text-white"
                    : "border-[#23262E] bg-[#08090C] text-[#C4BFB6] hover:border-[#FF4D2E]/60"
                }`}
              >
                {pos}
              </button>
            ))}
          </div>

          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter defense or W13 opp..."
            className="w-full rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 text-xs text-[#EDE8E0] placeholder:text-[#8F8A82] focus:border-[#FF4D2E] focus:outline-none sm:w-64"
          />
        </div>
      </section>

      <section
        className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5"
        data-testid="net-dvp-chart"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-[#FF4D2E]">
              32-Team Distribution
            </p>
            <h3 className="mt-1 font-display text-lg font-semibold text-[#EDE8E0]">
              {role} {mode === "net" ? "Net FP/G vs. Baseline" : "Raw FP/G Allowed"} (Rank #1 to #32)
            </h3>
          </div>
          <span className="font-mono text-[11px] text-[#8F8A82]">
            Rose = Toughest | Emerald = Softest
          </span>
        </div>

        <svg
          viewBox="0 0 760 180"
          className="mt-4 w-full"
          role="img"
          aria-label={`32-team ${mode} DvP distribution for ${role}`}
        >
          {mode === "net" && (
            <line x1="20" y1="90" x2="740" y2="90" stroke="#23262E" strokeWidth="1" />
          )}
          {chartRows.map((r, idx) => {
            const colW = 720 / Math.max(1, chartRows.length);
            const x = 20 + idx * colW + 2;
            const w = Math.max(8, colW - 4);
            if (mode === "net") {
              const val = r.netFpDiffPerGame;
              const h = Math.max(4, (Math.abs(val) / maxAbs) * 68);
              const y = val >= 0 ? 90 - h : 90;
              const fill = val >= 0 ? "#34D399" : "#FB7185";
              return (
                <g key={r.team}>
                  <rect x={x} y={y} width={w} height={h} rx="2" fill={fill} />
                  <text
                    x={x + w / 2}
                    y="172"
                    textAnchor="middle"
                    fill="#8F8A82"
                    className="font-mono text-[8px]"
                  >
                    {r.team}
                  </text>
                </g>
              );
            }
            const h = Math.max(6, (r.rawFpAllowedPerGame / maxAbs) * 135);
            const y = 152 - h;
            const fill = r.rawRank >= 24 ? "#34D399" : r.rawRank <= 9 ? "#FB7185" : "#FF4D2E";
            return (
              <g key={r.team}>
                <rect x={x} y={y} width={w} height={h} rx="2" fill={fill} />
                <text
                  x={x + w / 2}
                  y="172"
                  textAnchor="middle"
                  fill="#8F8A82"
                  className="font-mono text-[8px]"
                >
                  {r.team}
                </text>
              </g>
            );
          })}
        </svg>
      </section>

      <section className="overflow-hidden rounded-2xl border border-[#23262E] bg-[#12141A]">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] border-collapse text-left text-xs">
            <thead className="border-b border-[#23262E] bg-[#191C23] font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
              <tr>
                <th className="px-4 py-3">Defense</th>
                <th className="px-3 py-3">W13 Opp</th>
                <th className="px-3 py-3 text-right">GP</th>
                <th className="px-3 py-3 text-right">Net Rank</th>
                <th className="px-3 py-3 text-right">Net FP Diff</th>
                <th className="px-3 py-3 text-right">Raw Rank</th>
                <th className="px-3 py-3 text-right">Raw FP/G</th>
                <th className="px-3 py-3 text-right">Pass Yds/G</th>
                <th className="px-3 py-3 text-right">Rush Yds/G</th>
                <th className="px-3 py-3 text-right">Rec Yds/G</th>
                <th className="px-3 py-3 text-right">TDs/G</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#23262E]">
              {roleRows.map((row) => (
                <tr key={`${row.team}-${row.posDepth}`} className="hover:bg-[#191C23]/80">
                  <td className="px-4 py-2.5 font-mono font-bold text-[#EDE8E0]">{row.team}</td>
                  <td className="px-3 py-2.5 font-mono text-[#C4BFB6]">
                    {row.nextOpponent ?? "BYE"}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-[#8F8A82]">
                    {row.gamesPlayed}
                  </td>
                  <td className="px-3 py-2.5 text-right">
                    <span
                      className={`inline-block rounded border px-2 py-0.5 font-mono font-semibold ${rankHeatClass(row.netRank)}`}
                    >
                      #{row.netRank}
                    </span>
                  </td>
                  <td
                    className={`px-3 py-2.5 text-right font-mono font-semibold ${
                      row.netFpDiffPerGame >= 0 ? "text-emerald-300" : "text-rose-300"
                    }`}
                  >
                    {row.netFpDiffPerGame >= 0 ? "+" : ""}
                    {row.netFpDiffPerGame.toFixed(2)}
                  </td>
                  <td className="px-3 py-2.5 text-right">
                    <span
                      className={`inline-block rounded border px-2 py-0.5 font-mono ${rankHeatClass(row.rawRank)}`}
                    >
                      #{row.rawRank}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-[#EDE8E0]">
                    {row.rawFpAllowedPerGame.toFixed(2)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-[#C4BFB6]">
                    {row.passYdsAllowedPg.toFixed(1)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-[#C4BFB6]">
                    {row.rushYdsAllowedPg.toFixed(1)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-[#C4BFB6]">
                    {row.recYdsAllowedPg.toFixed(1)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-[#EDE8E0]">
                    {row.tdsAllowedPg.toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

export default NetDvpBoard;
