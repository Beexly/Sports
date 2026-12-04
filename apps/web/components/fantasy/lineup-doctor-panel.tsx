"use client";

import React, { useId, useMemo, useState } from "react";
import activeDkPoolData from "@/lib/fantasy/active-dk-nfl-pool.json";
import type { ContestFormat, LineupDoctorReport } from "@/lib/fantasy/lineup-doctor";

const SAMPLE_CLASSIC = [
  "Josh Allen",
  "Christian McCaffrey",
  "James Cook III",
  "Matthew Golden",
  "Khalil Shakir",
  "Jerry Jeudy",
  "Dalton Kincaid",
  "Juwan Johnson",
  "Vikings DST",
].join("\n");

interface AutocompleteCandidate {
  readonly name: string;
  readonly pos: string;
  readonly team: string;
  readonly salary: number;
  readonly status: string;
}

const AUTOCOMPLETE_POOL: readonly AutocompleteCandidate[] = activeDkPoolData.players
  .filter((p) => ["QB", "RB", "WR", "TE", "DST"].includes(p.pos))
  .map((p) => ({
    name: p.name,
    pos: p.pos,
    team: p.team,
    salary: p.salary,
    status: p.status,
  }));

export function LineupDoctorPanel({
  canSeeRepairs,
  onApplyLineupNames,
}: {
  readonly canSeeRepairs: boolean;
  readonly onApplyLineupNames?: (names: readonly string[], contestType: ContestFormat) => void;
}) {
  const inputId = useId();
  const modeId = useId();
  const quickSearchId = useId();
  const [open, setOpen] = useState(false);
  const [contestType, setContestType] = useState<ContestFormat>("classic");
  const [playersText, setPlayersText] = useState(SAMPLE_CLASSIC);
  const [quickQuery, setQuickQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<LineupDoctorReport | null>(null);

  const suggestions = useMemo(() => {
    const q = quickQuery.trim().toLowerCase();
    if (!q) return AUTOCOMPLETE_POOL.slice(0, 8);
    return AUTOCOMPLETE_POOL.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        p.team.toLowerCase().includes(q) ||
        p.pos.toLowerCase() === q,
    ).slice(0, 10);
  }, [quickQuery]);

  function addAutocompletePill(name: string) {
    const lines = playersText
      .split(/[\n,]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    if (!lines.includes(name)) {
      setPlayersText([...lines, name].join("\n"));
    }
    setQuickQuery("");
  }

  async function handleAudit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    const parsed = playersText
      .split(/[\n,]+/)
      .map((s) => s.trim())
      .filter(Boolean);

    try {
      const res = await fetch("/api/dfs/lineup-doctor", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ contestType, players: parsed }),
      });
      const data = (await res.json()) as LineupDoctorReport & { error?: string };
      if (!res.ok) {
        setError(data.error ?? "Unable to check lineup.");
        setReport(null);
      } else {
        setReport(data);
      }
    } catch {
      setError("Network error while checking lineup.");
      setReport(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section
      aria-labelledby="lineup-doctor-heading"
      className="surface-card mb-6 border border-mineral bg-eclipse px-5 py-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
            Pre-Kickoff Lineup Audit · Week 13 Starters &amp; Cap Check
          </p>
          <h2 id="lineup-doctor-heading" className="mt-0.5 font-display text-lg font-semibold text-ion-white">
            DraftKings Lineup Doctor (Quick Paste &amp; CSV Repair)
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <span className="border border-mineral bg-carbon px-2.5 py-1 font-mono text-[11px] text-orbital-cyan">
            {canSeeRepairs ? "Full Swap Repairs Unlocked" : "Free Check · Swaps in DFS Packs"}
          </span>
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="rounded border border-plasma bg-plasma px-3.5 py-1.5 font-mono text-xs font-semibold uppercase tracking-wider text-obsidian transition-opacity hover:opacity-90"
          >
            Open Quick Paste / CSV Doctor
          </button>
        </div>
      </div>

      {open && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="lineup-doctor-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          onKeyDown={(ev) => {
            if (ev.key === "Escape") setOpen(false);
          }}
        >
          <div className="max-h-[90vh] w-full max-w-3xl overflow-y-auto border border-mineral bg-eclipse p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-mineral pb-4">
              <div>
                <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
                  Week 13 Active Pool · Entity-Resolved Audit
                </p>
                <h3
                  id="lineup-doctor-modal-title"
                  className="mt-1 font-display text-2xl font-semibold text-ion-white"
                >
                  Quick Paste / CSV Lineup Doctor
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Close Lineup Doctor modal"
                className="rounded border border-mineral bg-carbon px-3 py-1 font-mono text-xs text-ion-1 hover:text-ion-white"
              >
                Close
              </button>
            </div>

            <form onSubmit={handleAudit} className="mt-4 space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label
                    htmlFor={modeId}
                    className="block font-mono text-xs uppercase tracking-wider text-ion-2"
                  >
                    Contest Format
                  </label>
                  <select
                    id={modeId}
                    value={contestType}
                    onChange={(ev) => setContestType(ev.target.value as ContestFormat)}
                    className="mt-1.5 w-full rounded border border-mineral bg-obsidian px-3 py-2 text-sm text-ion-white focus:border-plasma focus:outline-none"
                  >
                    <option value="classic">Classic ($50K · 9 Slots · 2-TE Legal)</option>
                    <option value="showdown">Showdown ($50K · 1 CPT + 5 FLEX)</option>
                  </select>
                </div>

                <div className="sm:col-span-2">
                  <label
                    htmlFor={quickSearchId}
                    className="block font-mono text-xs uppercase tracking-wider text-ion-2"
                  >
                    Quick Add Player / DST Pill
                  </label>
                  <input
                    id={quickSearchId}
                    type="text"
                    value={quickQuery}
                    onChange={(ev) => setQuickQuery(ev.target.value)}
                    placeholder="Type player, team, or DST (e.g. Matthew Golden, Vikings DST)..."
                    className="mt-1.5 w-full rounded border border-mineral bg-obsidian px-3 py-2 text-xs text-ion-white focus:border-plasma focus:outline-none"
                  />
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {suggestions.map((s) => (
                      <button
                        key={`${s.name}-${s.team}-${s.pos}`}
                        type="button"
                        onClick={() => addAutocompletePill(s.name)}
                        className="rounded border border-mineral bg-carbon px-2 py-0.5 font-mono text-[10px] text-ion-1 hover:border-orbital-cyan hover:text-ion-white"
                      >
                        + {s.name} ({s.pos} · {s.team}
                        {s.salary > 0 ? ` · $${s.salary.toLocaleString("en-US")}` : ` · ${s.status}`})
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between">
                  <label
                    htmlFor={inputId}
                    className="block font-mono text-xs uppercase tracking-wider text-ion-2"
                  >
                    Lineup Players (1 per line, comma-separated, or DK CSV names)
                  </label>
                  <button
                    type="button"
                    onClick={() => setPlayersText(SAMPLE_CLASSIC)}
                    className="font-mono text-[10px] text-orbital-cyan underline"
                  >
                    Load Week 13 Sample
                  </button>
                </div>
                <textarea
                  id={inputId}
                  rows={5}
                  value={playersText}
                  onChange={(ev) => setPlayersText(ev.target.value)}
                  className="mt-1.5 w-full rounded border border-mineral bg-obsidian p-3 font-mono text-xs text-ion-white focus:border-plasma focus:outline-none"
                  placeholder="Paste 9 Classic players or 6 Showdown players (Captain first)"
                />
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="submit"
                  disabled={loading}
                  className="rounded border border-plasma bg-plasma px-4 py-2 font-mono text-xs font-semibold uppercase tracking-wider text-obsidian transition-opacity hover:opacity-90 disabled:opacity-60"
                >
                  {loading ? "Checking Starters..." : "Run Lineup Check"}
                </button>
                <span className="text-xs text-ion-2">
                  Resolves DST aliases, flags OUT/BYE/backup QBs, and repairs unresolved slots under $50K.
                </span>
              </div>
            </form>

            <div aria-live="polite" className="mt-5">
              {error && (
                <div
                  role="alert"
                  className="rounded border border-alert/60 bg-alert/10 p-3 text-sm text-ion-white"
                >
                  {error}
                </div>
              )}

              {report && (
                <div className="space-y-4 rounded border border-mineral bg-carbon p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-mineral/60 pb-3">
                    <strong className={report.ok ? "text-verify" : "text-caution"}>
                      {report.ok
                        ? `PASS · Week ${report.week} Active Starters & Salary Verified`
                        : `ACTION NEEDED · ${report.issues.length} Issue${report.issues.length === 1 ? "" : "s"} Found`}
                    </strong>
                    <span className="font-mono text-xs text-ion-1">
                      Salary: ${report.totalSalary.toLocaleString("en-US")} / $
                      {report.salaryCap.toLocaleString("en-US")}
                      {report.projectedPoints !== null ? ` · Proj: ${report.projectedPoints} pts` : ""}
                    </span>
                  </div>

                  {report.issues.length > 0 && (
                    <ul className="list-disc space-y-1 pl-5 text-xs text-caution">
                      {report.issues.map((issue) => (
                        <li key={issue}>{issue}</li>
                      ))}
                    </ul>
                  )}

                  {report.recommendedFlexPlayer && (
                    <p className="text-xs text-orbital-cyan">
                      Late-swap FLEX placement: place {report.recommendedFlexPlayer} in FLEX for maximum kickoff flexibility.
                    </p>
                  )}

                  {report.suggestedSwaps && report.suggestedSwaps.length > 0 && (
                    <div className="rounded border border-verify/40 bg-obsidian p-3">
                      <div className="font-mono text-[10px] uppercase tracking-wider text-verify">
                        Optimal Cap-Legal Swap Repair
                      </div>
                      <ul className="mt-1 space-y-1 text-xs text-ion-white">
                        {report.suggestedSwaps.map((sw) => (
                          <li key={`${sw.slot}-${sw.dropName}`}>
                            [{sw.slot}] Drop {sw.dropName} (${sw.dropSalary.toLocaleString("en-US")}) · Add{" "}
                            <strong>{sw.addName}</strong> ({sw.addPos} · {sw.addTeam} · $
                            {sw.addSalary.toLocaleString("en-US")})
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {onApplyLineupNames && (
                    <button
                      type="button"
                      onClick={() => {
                        const sourceSlots = report.repairedLineup ?? report.slots;
                        onApplyLineupNames(
                          sourceSlots.map((s) => s.resolvedName),
                          report.contestType,
                        );
                        setOpen(false);
                      }}
                      className="rounded border border-orbital-cyan bg-orbital-cyan/15 px-3 py-1.5 font-mono text-xs font-semibold text-orbital-cyan"
                    >
                      Load {report.repairedLineup ? "Repaired " : ""}Lineup into Command Center
                    </button>
                  )}

                  {report.requiresUpgradeForRepairs && report.issues.length > 0 && (
                    <p className="text-xs text-ion-2">
                      Full optimal replacement suggestions and point totals unlock with any RedZone DFS or All-Access pack below.
                    </p>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
