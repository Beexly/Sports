import Link from "next/link";
import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";
import { isAdminSession } from "@/lib/auth/require-admin";
import { loadFounderCommandBrief } from "@/lib/ops/founder-command-brief";

export const dynamic = "force-dynamic";

function renderHeartbeatTone(status: "OK" | "STALE" | "MISSING"): string {
  if (status === "OK") return "border-verify/40 bg-verify/10 text-verify";
  if (status === "STALE") return "border-plasma/40 bg-plasma/10 text-plasma";
  return "border-alert/40 bg-alert/10 text-alert";
}

function asText(val: unknown, fallback = "-"): string {
  if (val === null || val === undefined) return fallback;
  const s = String(val).trim();
  return s.length > 0 ? s : fallback;
}

export default async function FounderCommandCenterPage(): Promise<JSX.Element> {
  const session = await auth();
  if (!session?.user || session.user.role !== "ADMIN" || !isAdminSession(session)) {
    redirect("/");
  }

  const briefRes = await loadFounderCommandBrief();
  const brief = briefRes.brief;

  return (
    <div className="min-h-screen bg-obsidian px-4 py-8 text-ion-1 sm:px-8">
      <div className="mx-auto max-w-6xl space-y-8">
        <header className="flex flex-wrap items-start justify-between gap-4 border-b border-titanium pb-6">
          <div>
            <p className="font-mono text-xs uppercase tracking-[0.2em] text-plasma">
              Founder Autonomous Operations | Private Command Center
            </p>
            <h1 className="mt-2 text-3xl font-bold text-ion-white">
              NFL + NBA Daily Action &amp; Pipeline Brief
            </h1>
            <p className="mt-1 text-sm text-ion-2">
              {brief?.actionSummary ??
                "Run `python3 scripts/ops/publish_founder_command_brief_to_neon.py` or trigger GitHub Actions Hands-Off Automation to hydrate Neon."}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <span
              className={`rounded-lg border px-3 py-1.5 font-mono text-xs uppercase ${
                brief?.systemHealth === "GREEN"
                  ? "border-verify/50 bg-verify/15 text-verify"
                  : "border-plasma/50 bg-plasma/15 text-plasma"
              }`}
            >
              {briefRes.sleepWindowActive
                ? "NEON SLEEP WINDOW (08:30-12:30 UTC)"
                : brief?.systemHealth ?? "PENDING_SYNC"}
            </span>
            <Link
              href="/admin/dashboard"
              className="rounded-lg border border-titanium bg-carbon px-3 py-1.5 text-xs font-semibold text-ion-1 hover:text-ion-white"
            >
              Admin Dashboard -&gt;
            </Link>
          </div>
        </header>

        {/* 1. Six-Pipeline Autonomous Heartbeat Grid */}
        <section className="space-y-3">
          <h2 className="font-mono text-xs uppercase tracking-[0.18em] text-ion-2">
            1. Autonomous Pipeline Heartbeats
          </h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {(brief?.heartbeats ?? []).map((hb) => (
              <div
                key={hb.key}
                className="rounded-xl border border-titanium bg-carbon/80 p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-ion-white">{hb.label}</p>
                  <span
                    className={`rounded border px-2 py-0.5 font-mono text-[10px] ${renderHeartbeatTone(
                      hb.status,
                    )}`}
                  >
                    {hb.status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-ion-2">{hb.detail}</p>
                <p className="mt-2 font-mono text-[11px] text-ion-3">
                  Items: {hb.itemCount} | Synced: {hb.updatedAtUtc ?? "N/A"}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* 2. Personal NFL Action Card */}
        <section className="space-y-3 rounded-xl border border-titanium bg-carbon/80 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-titanium/60 pb-3">
            <h2 className="font-mono text-xs uppercase tracking-[0.18em] text-plasma">
              2. Personal NFL Action Card ({brief?.nflCard.slateKey ?? "NFL"} | Season{" "}
              {brief?.nflCard.season ?? 2026} Week {brief?.nflCard.week ?? "-"})
            </h2>
            <span className="font-mono text-xs text-ion-2">
              {brief?.nflCard.plays.length ?? 0} official plays | Frozen:{" "}
              {brief?.nflCard.frozenAtUtc ?? "N/A"}
            </span>
          </div>
          {!brief || brief.nflCard.plays.length === 0 ? (
            <p className="text-sm text-ion-2">
              No active NFL official Sniper plays published yet for this window.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-titanium/60 font-mono text-[10px] uppercase text-ion-3">
                  <tr>
                    <th className="py-2 pr-3">Matchup</th>
                    <th className="py-2 pr-3">Market</th>
                    <th className="py-2 pr-3">Selection</th>
                    <th className="py-2 pr-3">Odds</th>
                    <th className="py-2 pr-3">Conviction</th>
                    <th className="py-2 pr-3">Edge</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-titanium/40 text-ion-1">
                  {brief.nflCard.plays.map((p, idx) => (
                    <tr key={asText(p.pickId ?? p.id, `nfl-${idx}`)}>
                      <td className="py-2 pr-3 font-semibold text-ion-white">
                        {asText(p.matchup)}
                      </td>
                      <td className="py-2 pr-3">{asText(p.market)}</td>
                      <td className="py-2 pr-3 font-semibold text-verify">
                        {asText(p.selection)}
                      </td>
                      <td className="py-2 pr-3 font-mono">{asText(p.american_odds)}</td>
                      <td className="py-2 pr-3 font-mono">{asText(p.confidence)}</td>
                      <td className="py-2 pr-3 font-mono">{asText(p.edge)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* 3. Personal NBA Action & Paper Card */}
        <section className="space-y-3 rounded-xl border border-titanium bg-carbon/80 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-titanium/60 pb-3">
            <h2 className="font-mono text-xs uppercase tracking-[0.18em] text-plasma">
              3. Personal NBA Daily Card ({brief?.nbaCard.slateDate ?? "Latest"})
            </h2>
            <span className="font-mono text-xs text-ion-2">
              {brief?.nbaCard.readinessTier ?? "TIER_B"} |{" "}
              {brief?.nbaCard.plays.length ?? 0} selections
            </span>
          </div>
          {!brief || brief.nbaCard.plays.length === 0 ? (
            <p className="text-sm text-ion-2">
              No active NBA daily selections loaded in Neon yet.
            </p>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {brief.nbaCard.plays.map((p, idx) => (
                <div
                  key={asText(p.pickId, `nba-${idx}`)}
                  className="rounded-lg border border-titanium/70 bg-obsidian p-3"
                >
                  <p className="font-mono text-[11px] text-ion-2">
                    {asText(p.matchup)} | {asText(p.market)}
                  </p>
                  <p className="mt-1 text-sm font-semibold text-ion-white">
                    {asText(p.selection)} ({asText(p.american_odds)})
                  </p>
                  <p className="mt-1 font-mono text-xs text-verify">
                    Edge: {asText(p.edge)} | Source: Pinnacle 487
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* 4. Live PrizePicks & Underdog +EV Slips */}
        <section className="space-y-3 rounded-xl border border-titanium bg-carbon/80 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-titanium/60 pb-3">
            <h2 className="font-mono text-xs uppercase tracking-[0.18em] text-plasma">
              4. Live PrizePicks &amp; Underdog +EV Board
            </h2>
            <Link href="/ev" className="font-mono text-xs text-plasma hover:text-ion-white">
              Open Full /ev Scanner -&gt;
            </Link>
          </div>
          {!brief || brief.evSlips.length === 0 ? (
            <p className="text-sm text-ion-2">
              No live soft-book edges loaded in this brief yet.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-titanium/60 font-mono text-[10px] uppercase text-ion-3">
                  <tr>
                    <th className="py-2 pr-3">Sport / Book</th>
                    <th className="py-2 pr-3">Player</th>
                    <th className="py-2 pr-3">Prop</th>
                    <th className="py-2 pr-3">Soft / Sharp</th>
                    <th className="py-2 pr-3">5-Flex EV</th>
                    <th className="py-2 pr-3">Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-titanium/40 text-ion-1">
                  {brief.evSlips.map((e, idx) => (
                    <tr key={asText(e.id, `ev-${idx}`)}>
                      <td className="py-2 pr-3 font-mono">
                        {asText(e.sport)} | {asText(e.book)}
                      </td>
                      <td className="py-2 pr-3 font-semibold text-ion-white">
                        {asText(e.player_name)} ({asText(e.team)})
                      </td>
                      <td className="py-2 pr-3">
                        {asText(e.direction)} {asText(e.stat_display)}
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {asText(e.soft_line)} / {asText(e.sharp_line)}
                      </td>
                      <td className="py-2 pr-3 font-mono text-verify">
                        +{asText(e.ev_5flex_pct)} pct
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {asText(e.conviction_score)}/100
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* 5. DraftKings Lineups & Film Room Lessons */}
        <section className="grid gap-5 lg:grid-cols-2">
          <div className="space-y-3 rounded-xl border border-titanium bg-carbon/80 p-5">
            <div className="flex items-center justify-between gap-2 border-b border-titanium/60 pb-3">
              <h2 className="font-mono text-xs uppercase tracking-[0.18em] text-plasma">
                5A. DraftKings Showdown Lineups (Week {brief?.dfsLineups.week ?? "-"})
              </h2>
              <Link href="/fantasy/dfs" className="font-mono text-xs text-plasma hover:text-ion-white">
                Open DFS Workbench -&gt;
              </Link>
            </div>
            {(brief?.dfsLineups.showdownLineups ?? []).length === 0 ? (
              <p className="text-sm text-ion-2">No Showdown lineups populated yet.</p>
            ) : (
              <div className="space-y-3">
                {brief?.dfsLineups.showdownLineups.map((lu, idx) => {
                  const cap = (lu.captain ?? {}) as Record<string, unknown>;
                  const flex = Array.isArray(lu.flex)
                    ? (lu.flex as Record<string, unknown>[])
                    : [];
                  return (
                    <div
                      key={`sd-${idx}`}
                      className="rounded-lg border border-titanium/70 bg-obsidian p-3 text-xs"
                    >
                      <div className="flex items-center justify-between font-mono text-ion-white">
                        <span>
                          Lineup {asText(lu.lineupIndex, String(idx + 1))} | CPT:{" "}
                          {asText(cap.name)} ({asText(cap.team)})
                        </span>
                        <span className="text-verify">
                          ${asText(lu.totalSalary)} | {asText(lu.projectedPoints)} pts
                        </span>
                      </div>
                      <p className="mt-1 text-ion-2">
                        FLEX: {flex.map((f) => `${asText(f.name)} (${asText(f.team)})`).join(", ")}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div className="space-y-3 rounded-xl border border-titanium bg-carbon/80 p-5">
            <h2 className="border-b border-titanium/60 pb-3 font-mono text-xs uppercase tracking-[0.18em] text-plasma">
              5B. Film Room &amp; Reinforcement Lessons Learned
            </h2>
            <p className="font-mono text-xs text-ion-2">
              NFL Coverage: {brief?.filmRoomSummary.nflGamesAnalyzed ?? 0} games /{" "}
              {brief?.filmRoomSummary.nflPlaysAnalyzed ?? 0} snaps | NBA Coverage:{" "}
              {brief?.filmRoomSummary.nbaGamesAnalyzed ?? 0} games
            </p>
            {(brief?.filmRoomSummary.highlights ?? []).length === 0 ? (
              <p className="text-sm text-ion-2">
                Post-game snap film room lessons will appear after the next settlement run.
              </p>
            ) : (
              <ul className="list-disc space-y-2 pl-5 text-xs leading-relaxed text-ion-1">
                {brief?.filmRoomSummary.highlights.map((item, idx) => (
                  <li key={`lesson-${idx}`}>{item}</li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
