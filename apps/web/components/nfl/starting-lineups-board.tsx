"use client";

import { useMemo, useState } from "react";
import rawSnapshot from "@/lib/nfl-analytics/starting-lineups-snapshot.json";
import { getPositionBadgeClass } from "@/lib/ui/position-colors";
import type {
  LineupStarter,
  LineupTeamBlock,
  StarterStatusBadge,
  StartingLineupsSnapshot,
} from "@/lib/nfl-analytics/types";

const SNAPSHOT = rawSnapshot as StartingLineupsSnapshot;

function statusBadgeClass(status: StarterStatusBadge): string {
  switch (status) {
    case "CONFIRMED":
      return "border-verify/40 bg-verify/15 text-verify";
    case "QUESTIONABLE":
      return "border-caution/40 bg-caution/15 text-caution";
    case "OUT":
      return "border-alert/40 bg-alert/15 text-alert";
    default:
      return "border-[#23262E] bg-[#191C23] text-[#C4BFB6]";
  }
}

function formatMoneyline(ml: number | null): string {
  if (ml === null) return "-";
  return ml > 0 ? `+${ml}` : `${ml}`;
}

function formatKickoff(utc: string): string {
  if (!utc) return "TBD";
  const d = new Date(utc);
  if (Number.isNaN(d.getTime())) return utc;
  return d.toLocaleString("en-US", {
    weekday: "short",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    timeZone: "America/New_York",
  });
}

function TeamStartersColumn({
  block,
  sideLabel,
}: {
  block: LineupTeamBlock;
  sideLabel: "AWAY" | "HOME";
}) {
  return (
    <div className="rounded-xl border border-[#23262E] bg-[#08090C] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#23262E] pb-3">
        <div>
          <span className="font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            {sideLabel} {block.record ? `(${block.record})` : ""}
          </span>
          <h4 className="font-display text-lg font-semibold text-[#EDE8E0]">
            {block.displayName}
          </h4>
        </div>
        <div className="text-right font-mono text-[11px]">
          <div className="font-semibold text-[#FF4D2E]">{block.lineBadge}</div>
          <div className="text-[#C4BFB6]">
            Moneyline {formatMoneyline(block.moneyline)} | Imp{" "}
            {block.impliedTotal !== null ? block.impliedTotal.toFixed(1) : "-"}
          </div>
        </div>
      </div>

      <div className="mt-3 divide-y divide-[#23262E]">
        {block.starters.map((st: LineupStarter) => (
          <div
            key={`${block.team}-${st.slotLabel}-${st.name}`}
            className="flex items-center justify-between gap-2 py-2 text-xs"
          >
            <div className="flex min-w-0 items-center gap-2">
              <span
                className={`inline-block w-10 shrink-0 rounded border px-1.5 py-0.5 text-center font-mono text-[10px] font-semibold ${getPositionBadgeClass(st.pos)}`}
              >
                {st.slotLabel}
              </span>
              <div className="min-w-0">
                <div className="truncate font-semibold text-[#EDE8E0]">{st.name}</div>
                {st.injuryNote && (
                  <div className="truncate font-mono text-[10px] text-caution">
                    {st.injuryNote}
                  </div>
                )}
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-2">
              <span
                className={`rounded border px-1.5 py-0.5 font-mono text-[9px] font-semibold ${statusBadgeClass(st.statusBadge)}`}
              >
                {st.statusBadge}
              </span>
              <span className="w-14 text-right font-mono text-[11px] text-[#C4BFB6]">
                {st.dkSalary ? `$${st.dkSalary.toLocaleString("en-US")}` : "-"}
              </span>
              <span className="w-10 text-right font-mono text-[11px] font-semibold text-[#EDE8E0]">
                {st.projection !== null ? st.projection.toFixed(1) : "-"}
              </span>
            </div>
          </div>
        ))}
      </div>

      {block.outPlayers && block.outPlayers.length > 0 && (
        <div
          data-testid={`out-players-${block.team}`}
          className="mt-3 rounded-lg border border-alert/35 bg-alert/10 px-3 py-2"
        >
          <div className="font-mono text-[10px] font-semibold uppercase tracking-wider text-alert">
            Out / Inactive
          </div>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {block.outPlayers.map((op) => (
              <span
                key={`${block.team}-out-${op.player}`}
                className="inline-flex items-center gap-1 rounded border border-alert/30 bg-[#08090C] px-2 py-0.5 font-mono text-[10px] text-[#EDE8E0]"
              >
                <span className="font-semibold text-alert">{op.pos}</span>
                <span>{op.player}</span>
                <span className="text-[#8F8A82]">({op.status})</span>
              </span>
            ))}
          </div>
        </div>
      )}

      {block.xIntelNotes && block.xIntelNotes.length > 0 && (
        <div
          data-testid={`x-intel-notes-${block.team}`}
          className="mt-2.5 rounded-lg border border-signal/35 bg-signal/10 px-3 py-2"
        >
          <div className="font-mono text-[10px] font-semibold uppercase tracking-wider text-signal-soft">
            Live Beat &amp; Weather Intel
          </div>
          <ul className="mt-1 space-y-1 text-[11px] leading-snug text-[#EDE8E0]">
            {block.xIntelNotes.map((note) => (
              <li key={`${block.team}-xnote-${note}`}>{note}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export function StartingLineupsBoard({
  snapshot = SNAPSHOT,
}: {
  snapshot?: StartingLineupsSnapshot;
}) {
  const [search, setSearch] = useState<string>("");
  const [hideFinal, setHideFinal] = useState<boolean>(false);

  const games = useMemo(() => {
    const q = search.trim().toLowerCase();
    return snapshot.games.filter((g) => {
      if (hideFinal && g.status === "STATUS_FINAL") return false;
      if (!q) return true;
      if (g.matchup.toLowerCase().includes(q) || g.venue.toLowerCase().includes(q)) return true;
      const inAway = g.away.starters.some((s) => s.name.toLowerCase().includes(q));
      const inHome = g.home.starters.some((s) => s.name.toLowerCase().includes(q));
      return inAway || inHome;
    });
  }, [snapshot.games, search, hideFinal]);

  return (
    <div className="space-y-6" data-testid="starting-lineups-board">
      <section className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-[#FF4D2E]">
              Week {snapshot.meta.week} Matchups &amp; Offensive Starters
            </p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-[#EDE8E0]">
              {games.length} NFL Games Active on Slate
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 font-mono text-xs text-[#C4BFB6]">
              <input
                type="checkbox"
                checked={hideFinal}
                onChange={(e) => setHideFinal(e.target.checked)}
                className="accent-[#FF4D2E]"
              />
              <span>Upcoming Only</span>
            </label>
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search team or starter..."
              className="w-60 rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-2 text-xs text-[#EDE8E0] placeholder:text-[#8F8A82] focus:border-[#FF4D2E] focus:outline-none"
            />
          </div>
        </div>
      </section>

      <div className="space-y-5">
        {games.map((g) => (
          <article
            key={g.eventId || g.matchup}
            data-testid="starting-lineup-card"
            className="rounded-2xl border border-[#23262E] bg-[#12141A] p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#23262E] pb-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-display text-xl font-semibold text-[#EDE8E0]">
                    {g.matchup}
                  </h3>
                  <span className="rounded border border-[#23262E] bg-[#08090C] px-2 py-0.5 font-mono text-[10px] text-[#C4BFB6]">
                    {g.env === "IN" ? "INDOOR" : "OUTDOOR"}
                  </span>
                  <span className="rounded border border-[#23262E] bg-[#08090C] px-2 py-0.5 font-mono text-[10px] text-[#8F8A82]">
                    {g.status === "STATUS_FINAL" ? "FINAL" : "SCHEDULED"}
                  </span>
                </div>
                <p className="mt-1 font-mono text-[11px] text-[#8F8A82]">
                  {formatKickoff(g.kickoffUtc)} ET | {g.venue}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
                <span className="rounded-lg border border-[#FF4D2E]/40 bg-[#FF4D2E]/10 px-3 py-1.5 font-semibold text-[#EDE8E0]">
                  Spread: {g.spreadDisplay}
                </span>
                <span className="rounded-lg border border-[#23262E] bg-[#08090C] px-3 py-1.5 text-[#C4BFB6]">
                  Total: {g.total !== null ? g.total.toFixed(1) : "-"}
                </span>
              </div>
            </div>

            <div className="mt-4 grid gap-4 lg:grid-cols-2">
              <TeamStartersColumn block={g.away} sideLabel="AWAY" />
              <TeamStartersColumn block={g.home} sideLabel="HOME" />
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}

export default StartingLineupsBoard;
