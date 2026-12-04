import Link from "next/link";
import { Shell, Cards, Badge, DataTable, StatusRibbon, BarChart, SectionHeader } from "../_components";
import { loadPlayers } from "@/lib/statking/product";
import { loadPublicWeek12Board } from "@/lib/slate/week12-public-board-loader";
import { loadPublicWeek13Board } from "@/lib/slate/week13-public-board-loader";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { OfferEmailCaptureBar } from "@/components/conversion/offer-email-capture-bar";

export const dynamic = "force-dynamic";

export const metadata = {
  title: "Player Status & Movement: Injuries, Roles & Trends",
  description: "Current injury/role status mapped to fantasy impact, NFL Sunday and MNF injury designations, plus the players whose usage, role, or trend is moving most: one place for what changed.",
  alternates: { canonical: "/stats/injuries" },
};

interface ParsedInjuryEntry {
  readonly player: string;
  readonly position: string;
  readonly status: string;
}

function parseInjuryLine(raw: string): ParsedInjuryEntry {
  const match = raw.match(/^(.+?)\s*\(([^)]+)\)\s*:\s*(.+)$/);
  if (match) {
    return {
      player: (match[1] ?? "").trim(),
      position: (match[2] ?? "").trim().toUpperCase(),
      status: (match[3] ?? "").trim(),
    };
  }
  const colonIdx = raw.indexOf(":");
  if (colonIdx !== -1) {
    return {
      player: raw.slice(0, colonIdx).trim(),
      position: "",
      status: raw.slice(colonIdx + 1).trim(),
    };
  }
  return { player: raw.trim(), position: "", status: "Listed" };
}

function statusPillClass(status: string): string {
  const lower = status.toLowerCase();
  if (lower.includes("out")) return "border-alert/50 bg-alert/15 text-alert";
  if (lower.includes("injured reserve") || lower === "ir") {
    return "border-alert/40 bg-eclipse text-ion-1";
  }
  if (lower.includes("doubtful")) return "border-caution/60 bg-caution/15 text-caution";
  return "border-orbital-cyan/40 bg-orbital-cyan/10 text-orbital-cyan";
}

function summarizeAffectedMarkets(entries: readonly ParsedInjuryEntry[]): string {
  const groups = new Set<string>();
  for (const entry of entries) {
    const pos = entry.position;
    if (pos === "QB") groups.add("QB passing & team totals");
    else if (pos === "RB" || pos === "FB") groups.add("RB rushing & receiving shares");
    else if (pos === "WR" || pos === "TE") groups.add("WR/TE target share & receiving props");
    else if (pos === "OT" || pos === "G" || pos === "C" || pos === "OL") {
      groups.add("O-line pass protection & rush lanes");
    } else if (pos === "CB" || pos === "S") groups.add("Secondary coverage & passing ceilings");
    else if (pos === "DE" || pos === "DT" || pos === "LB" || pos === "DL") {
      groups.add("Front-seven pressure & rush defense");
    }
  }
  if (groups.size === 0) return "General roster depth & snap rotation";
  return Array.from(groups).slice(0, 3).join("; ");
}

function formatKickoffEt(iso: string, fallbackWeekday: string): string {
  if (!iso) return fallbackWeekday || "Upcoming";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return fallbackWeekday || "Upcoming";
  try {
    return `${new Intl.DateTimeFormat("en-US", {
      timeZone: "America/New_York",
      weekday: "short",
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    }).format(dt)} ET`;
  } catch {
    return fallbackWeekday || iso;
  }
}

export default function Page() {
  const players = loadPlayers();
  const flagged = players.filter(p => p.status !== "Active");
  const active = players.filter(p => p.status === "Active");
  const risers = [...players].sort((a, b) => b.trend_score - a.trend_score).slice(0, 15);
  const week13Board = loadPublicWeek13Board();
  const week12Board = loadPublicWeek12Board();
  const activeSlate = getActiveSlateMeta();
  const usingWeek13Board = activeSlate.week >= 13 && week13Board.games.length > 0;
  const activeBoard = usingWeek13Board ? week13Board : week12Board;
  const isArchivedW12Snapshot = !usingWeek13Board && activeSlate.week > 12;

  let outCount = 0;
  let doubtfulCount = 0;
  let questionableCount = 0;
  let irCount = 0;

  for (const game of activeBoard.games) {
    for (const list of Object.values(game.injuries)) {
      for (const line of list) {
        const lower = parseInjuryLine(line).status.toLowerCase();
        if (lower.includes("out")) outCount += 1;
        else if (lower.includes("doubtful")) doubtfulCount += 1;
        else if (lower.includes("injured reserve") || lower === "ir") irCount += 1;
        else questionableCount += 1;
      }
    }
  }

  return (
    <Shell title="Player Status & Movement" eyebrow="What changed">
      <StatusRibbon status={flagged.length > 0 ? "blocked" : "active"} label={flagged.length > 0 ? `${flagged.length} players with status flags` : "No active injury flags"} />
      <Cards items={[
        { label: "Players tracked", value: players.length },
        { label: "Status flags", value: flagged.length },
        { label: "Active", value: active.length },
        { label: "High volatility", value: players.filter(p => p.volatility_score >= 60).length }
      ]} />

      {/* Active Slate / Archived Snapshot Injury Board */}
      <SectionHeader
        eyebrow={
          usingWeek13Board
            ? `Live NFL ${activeSlate.slateLabel} Board`
            : isArchivedW12Snapshot
              ? `${activeSlate.slateLabel} Injury Desk | Archived W12 Snapshot`
              : "Live NFL Week 12 Board"
        }
        title={
          usingWeek13Board
            ? `Live ${activeSlate.slateLabel} Sunday, SNF & MNF Injury Report`
            : isArchivedW12Snapshot
              ? `${activeSlate.slateLabel} NFL Injury & Role Tracker`
              : "Live Week 12 Sunday & MNF Injury Report"
        }
        action={{ label: "Open Free +EV Scanner", href: "/ev" }}
      />
      <div className="-mt-4 flex flex-wrap items-center justify-between gap-3">
        <p className="max-w-3xl text-sm text-ion-1">
          {usingWeek13Board
            ? `Team-sorted Out, Doubtful, Questionable, and Injured Reserve designations across all ${activeBoard.games.length} upcoming ${activeSlate.slateLabel} Sunday, SNF, and MNF matchups, paired with the position groups and prop markets most exposed to pre-inactives status swings.`
            : isArchivedW12Snapshot
              ? `${activeSlate.slateLabel} pre-inactives designations refresh ahead of Sunday kickoff. The latest completed Week 12 snapshot (${activeBoard.games.length} matchups) is archived below with position-group prop exposure notes.`
              : `Team-sorted Out, Doubtful, Questionable, and Injured Reserve designations across all ${activeBoard.games.length} upcoming Week 12 Sunday and Monday Night matchups, paired with the position groups and prop markets most exposed to pre-inactives status swings.`}
        </p>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <Link
            href="/packages#sunday-full-slate-pack"
            className="inline-flex min-h-[38px] items-center rounded-lg border border-plasma/60 bg-plasma/10 px-3 py-1.5 font-semibold text-plasma transition hover:bg-plasma hover:text-plasma-ink"
          >
            Sunday Slate Pack ($29 / $39 Credit-Back) -&gt;
          </Link>
          <Link
            href="/ev"
            className="inline-flex min-h-[38px] items-center rounded-lg border border-mineral-hi bg-eclipse px-3 py-1.5 font-semibold text-ion-white transition hover:border-plasma"
          >
            Free Live /ev Scanner -&gt;
          </Link>
        </div>
      </div>

      {activeBoard.games.length > 0 ? (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="border border-mineral bg-eclipse p-3.5">
              <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-ion-2">Matchups Tracked</p>
              <p className="mt-1 font-numerals text-2xl font-bold tabular-nums text-ion-white">{activeBoard.games.length}</p>
            </div>
            <div className="border border-alert/40 bg-eclipse p-3.5">
              <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-alert">Out / Injured Reserve</p>
              <p className="mt-1 font-numerals text-2xl font-bold tabular-nums text-ion-white">
                {outCount} Out / {irCount} IR
              </p>
            </div>
            <div className="border border-orbital-cyan/40 bg-eclipse p-3.5">
              <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-orbital-cyan">Questionable / Doubtful</p>
              <p className="mt-1 font-numerals text-2xl font-bold tabular-nums text-ion-white">
                {questionableCount} Q / {doubtfulCount} D
              </p>
            </div>
            <div className="border border-mineral bg-eclipse p-3.5">
              <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-ion-2">Board Snapshot (UTC)</p>
              <p className="mt-1 font-mono text-xs font-semibold text-ion-1">
                {activeBoard.generatedAtUtc ?? `${activeSlate.slateLabel} feed`}
              </p>
            </div>
          </div>

          <div
            data-testid={usingWeek13Board ? "week13-live-injury-board" : "week12-live-injury-board"}
            className="grid gap-4 lg:grid-cols-2"
          >
            {activeBoard.games.map((game) => {
              const teamKeys = Object.keys(game.injuries).sort((a, b) => {
                if (a === game.awayTeam) return -1;
                if (b === game.awayTeam) return 1;
                return a.localeCompare(b);
              });
              const allParsed = teamKeys.flatMap((team) =>
                (game.injuries[team] ?? []).map(parseInjuryLine),
              );
              const marketExposure = summarizeAffectedMarkets(allParsed);

              return (
                <article
                  key={game.matchup}
                  className="flex flex-col gap-3 rounded-lg border border-mineral bg-eclipse p-4"
                >
                  <header className="flex flex-wrap items-center justify-between gap-2 border-b border-mineral/80 pb-2.5">
                    <div>
                      <h3 className="font-display text-lg font-bold text-ion-white">
                        {game.awayTeam} @ {game.homeTeam}
                      </h3>
                      <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                        {formatKickoffEt(game.commenceTimeUtc, game.weekday)} ·{" "}
                        {game.environment === "indoor_dome" ? "Indoor Dome" : "Outdoors"}
                      </p>
                    </div>
                    <span className="rounded border border-mineral bg-carbon px-2 py-1 font-mono text-[11px] text-ion-1">
                      {allParsed.length} listed
                    </span>
                  </header>

                  <div className="grid gap-3 sm:grid-cols-2">
                    {teamKeys.map((team) => {
                      const items = (game.injuries[team] ?? []).map(parseInjuryLine);
                      return (
                        <div key={team} className="space-y-2">
                          <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-orbital-cyan">
                            {team} ({items.length})
                          </p>
                          <ul className="space-y-1.5">
                            {items.length > 0 ? (
                              items.map((entry, idx) => (
                                <li
                                  key={`${team}-${entry.player}-${idx}`}
                                  className="flex items-center justify-between gap-2 rounded border border-mineral/70 bg-carbon/60 px-2.5 py-1.5 text-xs"
                                >
                                  <span className="min-w-0 truncate text-ion-white">
                                    {entry.player}
                                    {entry.position ? (
                                      <span className="ml-1 font-mono text-[11px] text-ion-2">
                                        ({entry.position})
                                      </span>
                                    ) : null}
                                  </span>
                                  <span
                                    className={`shrink-0 rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase ${statusPillClass(entry.status)}`}
                                  >
                                    {entry.status}
                                  </span>
                                </li>
                              ))
                            ) : (
                              <li className="rounded border border-mineral/50 bg-carbon/40 px-2.5 py-1.5 text-xs text-ion-2">
                                No active injury designations listed.
                              </li>
                            )}
                          </ul>
                        </div>
                      );
                    })}
                  </div>

                  <p className="mt-auto border-t border-mineral/70 pt-2.5 text-xs text-ion-2">
                    <span className="font-semibold text-ion-1">Position &amp; prop exposure:</span>{" "}
                    {marketExposure}
                  </p>
                </article>
              );
            })}
          </div>
        </>
      ) : (
        <p className="border border-mineral bg-eclipse/40 px-4 py-4 text-sm text-ion-1">
          {activeSlate.slateLabel} injury designations are refreshing. Check back ahead of Sunday inactives.
        </p>
      )}

      <OfferEmailCaptureBar surface="injuries" />

      <SectionHeader eyebrow="Status" title="Injury &amp; role status" />
      <p className="-mt-4 text-sm text-ion-1">
        Current status mapped to role and fantasy impact, so a designation reads as a usage consequence, not just a label.
      </p>
      <Badge tone="warn">Official injury designations require a licensed feed; status shown is from public roster signal.</Badge>
      {flagged.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-3">
          {flagged.slice(0, 3).map(p => (
            <div key={p.player_id} className="border border-alert/30 bg-alert/5 p-4 rounded">
              <p className="text-alert font-semibold text-sm mb-1">{String(p.status ?? "")}</p>
              <p className="text-ion-white font-semibold">{p.name}</p>
              <p className="text-xs text-ion-2 mb-2">{p.team} · {p.position}</p>
              {/* Bars measure magnitude, not danger - neutral fill; the alert
                  tone stays on the status label and card border, where the
                  semantics actually live. */}
              <BarChart items={[
                { label: "Usage impact", value: Number(p.usage_score ?? 0), max: 100, tone: "neutral" },
                { label: "Fantasy impact", value: Number(p.fantasy_edge ?? 0), max: 100, tone: "neutral" }
              ]} />
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-ion-1 py-4 px-4 border border-mineral bg-eclipse/40">No status flags in the current fixture snapshot.</p>
      )}
      {flagged.length > 0 && (
        <DataTable
          caption="Flagged players: team, position, status designation, usage, fantasy edge, and missing data fields"
          rows={flagged.map(p => ({
            player: String(p.name ?? ""),
            team: String(p.team ?? ""),
            position: String(p.position ?? ""),
            status: String(p.status ?? ""),
            usage: Number(p.usage_score ?? 0),
            fantasy_edge: Number(p.fantasy_edge ?? 0),
            missing_data: Array.isArray(p.missing_data) ? p.missing_data.join("; ") : ""
          }))}
          maxRows={50}
        />
      )}

      <SectionHeader eyebrow="Movement" title="Movement watch" />
      <p className="-mt-4 text-sm text-ion-1">
        The players whose role, usage, or trend is moving most: the changes worth acting on before the market catches up.
      </p>
      <Badge tone="warn">Graded-alert email &amp; push delivery is an Elite feature and owner-gated; this is the underlying signal layer.</Badge>
      <p className="font-mono text-xs uppercase tracking-[0.2em] text-ion-2">Top {risers.length} by trend score</p>
      {risers.length === 0 ? (
        <p className="-mt-4 border border-mineral bg-eclipse/40 px-4 py-4 text-sm text-ion-1">No players in the current snapshot, so no movers to rank yet.</p>
      ) : (
      <div className="-mt-4 space-y-2">
        {risers.map(p => (
          <Link key={p.player_id} href={"/stats/player/" + p.player_id} className="flex items-center justify-between border border-mineral bg-eclipse p-3 hover:border-orbital-cyan transition-colors">
            <div>
              <p className="text-ion-white font-medium">{p.name}</p>
              <p className="text-xs text-ion-2">{p.team} · {p.position}</p>
            </div>
            <div className="text-right">
              <p className="font-mono text-sm tabular-nums text-orbital-cyan">{p.trend_score}</p>
              <p className="text-xs text-ion-2">trend score</p>
            </div>
          </Link>
        ))}
      </div>
      )}
    </Shell>
  );
}
