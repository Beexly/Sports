import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Atmosphere } from "@/components/ui/atmosphere";
import {
  NBA_LINEUP_SIZE,
  NBA_SALARY_CAP,
  loadNbaDfsSlateAsync,
} from "@/lib/fantasy/nba-slate";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "NBA Daily Fantasy Slate & Player Projections | Galaxy Sports Edge" },
  description:
    "DraftKings NBA Classic slate, active roster checks, and basketball player projections.",
  alternates: { canonical: "/fantasy/nba" },
};

export default async function NbaFantasyPage() {
  const slate = await loadNbaDfsSlateAsync();
  const isLive =
    slate.status === "LIVE" &&
    (slate.players.length > 0 || slate.stage3Projections.length > 0);
  const featuredLineup = slate.salaryVerified ? (slate.topLineups[0] ?? null) : null;

  return (
    <div className="flex min-h-screen flex-col bg-obsidian">
      <Atmosphere />
      <Nav />

      <main id="main-content" className="flex-1">
        <section className="relative isolate overflow-hidden px-4 pb-8 pt-24 sm:px-6 lg:px-8">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-96"
            style={{
              background:
                "radial-gradient(60% 80% at 50% 0%, rgba(255,77,46, 0.08), transparent 70%)",
            }}
          />
          <div className="mx-auto max-w-5xl">
            <p className="eyebrow text-ion-blue">
              Fantasy | NBA | DraftKings Classic &amp; Rotation Projections
            </p>
            <h1
              className="mt-5 font-display text-balance text-ion-white"
              style={{
                fontSize: "clamp(2.5rem, 7vw, 4.75rem)",
                lineHeight: 1.0,
                letterSpacing: "-0.02em",
              }}
            >
              {isLive
                ? "NBA Daily Fantasy Slate"
                : "NBA Slate Unavailable"}
            </h1>
            <p className="mt-5 max-w-2xl text-lg text-ion-1">
              {isLive
                ? slate.salaryVerified
                  ? "Active DraftKings NBA salaries, injury-screened player availability, and matchup-adjusted basketball projections."
                  : "Injury-screened player availability and matchup-adjusted basketball projections. Official DraftKings draftables salaries are pending verification for this slate."
                : "No verified DraftKings NBA slate or active matchup projection files are open right now. Check back ahead of tipoff for updated availability and player projections."}
            </p>
          </div>
        </section>

        {!isLive ? (
          <section className="px-4 pb-24 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-5xl">
              <div
                data-testid="nba-slate-offday"
                className="surface-card border border-titanium bg-eclipse p-6 sm:p-8"
              >
                <p className="font-mono text-xs uppercase tracking-[0.16em] text-plasma">
                  Status: {slate.status}
                </p>
                <h2 className="mt-2 text-xl font-semibold text-ion-white">
                  Off-Day or Slate Pending
                </h2>
                <p className="mt-2 max-w-2xl text-sm leading-relaxed text-ion-1">
                  {slate.reason ??
                    "No active NBA slate is loaded right now. We fail closed rather than display placeholder players."}
                </p>
                <div className="mt-6 flex flex-wrap gap-3">
                  <Link href="/ev" className="btn btn-ghost">
                    Open Live Price Gaps -&gt;
                  </Link>
                  <Link href="/fantasy" className="btn btn-ghost">
                    Fantasy Hub -&gt;
                  </Link>
                </div>
              </div>
            </div>
          </section>
        ) : (
          <>
            <section className="px-4 pb-6 sm:px-6 lg:px-8">
              <div className="mx-auto max-w-5xl">
                <div className="rounded-xl border border-plasma/40 bg-plasma/10 px-4 py-3">
                  <p className="font-mono text-xs uppercase tracking-[0.16em] text-plasma">
                    {slate.salaryVerified ? "Live Verified Slate" : "Live Slate"} |{" "}
                    {slate.slateDate ?? "Active Window"}
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-ion-1 tabular-nums">
                    {slate.games.length} active NBA matchups |{" "}
                    {slate.stage0ExcludedCount} out, doubtful, or inactive
                    players filtered before projection | DraftKings Classic $
                    {NBA_SALARY_CAP.toLocaleString()} cap ({NBA_LINEUP_SIZE}{" "}
                    roster spots: PG, SG, SF, PF, C, G, F, UTIL).
                    {slate.lobby
                      ? ` Lobby snapshot: ${slate.lobby.contestsCount.toLocaleString()} contests across ${slate.lobby.draftGroupsCount} draft groups.`
                      : ""}
                  </p>
                </div>
              </div>
            </section>

            {slate.games.length > 0 && (
              <section className="px-4 pb-6 sm:px-6 lg:px-8">
                <div className="mx-auto max-w-5xl">
                  <div className="surface-card overflow-hidden">
                    <div className="border-b border-titanium px-4 py-3 sm:px-5">
                      <h2 className="text-lg font-semibold text-ion-white">
                        Matchup Environment &amp; Rest Spots
                      </h2>
                      <p className="mt-1 text-xs text-ion-2">
                        Projected game totals, expected margins, and back-to-back
                        rest flags across tonight&apos;s slate.
                      </p>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[600px] text-left text-sm">
                        <thead>
                          <tr className="border-b border-titanium font-mono text-[11px] uppercase tracking-wider text-ion-2">
                            <th scope="col" className="px-4 py-3 font-medium">
                              Matchup
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              Proj Total
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              Home Margin
                            </th>
                            <th scope="col" className="px-4 py-3 font-medium">
                              Rest Spot
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {slate.games.map((g) => {
                            const restTags: string[] = [];
                            if (g.awayB2b) restTags.push(`${g.awayTeam} B2B`);
                            if (g.homeB2b) restTags.push(`${g.homeTeam} B2B`);
                            return (
                              <tr
                                key={g.gameId}
                                className="border-b border-titanium/60 last:border-0"
                              >
                                <td className="px-4 py-2.5 font-semibold text-ion-white">
                                  {g.matchup}
                                </td>
                                <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                  {g.expectedTotal.toFixed(1)}
                                </td>
                                <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                  {g.expectedMargin >= 0 ? "+" : ""}
                                  {g.expectedMargin.toFixed(1)}
                                </td>
                                <td className="px-4 py-2.5 font-mono text-xs text-ion-2">
                                  {restTags.length > 0
                                    ? restTags.join(" | ")
                                    : "Standard Rest"}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </section>
            )}

            {slate.salaryVerified && slate.players.length > 0 && (
              <section className="px-4 pb-6 sm:px-6 lg:px-8">
                <div className="mx-auto max-w-5xl">
                  <div className="surface-card overflow-hidden">
                    <div className="border-b border-titanium px-4 py-3 sm:px-5">
                      <h2 className="text-lg font-semibold text-ion-white">
                        DraftKings Classic Priced Pool
                      </h2>
                      <p className="mt-1 text-xs text-ion-2 tabular-nums">
                        {slate.players.length} active players with
                        DraftKings draftables salaries and fantasy point projections.
                      </p>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[620px] text-left text-sm">
                        <thead>
                          <tr className="border-b border-titanium font-mono text-[11px] uppercase tracking-wider text-ion-2">
                            <th scope="col" className="px-4 py-3 font-medium">
                              Player
                            </th>
                            <th scope="col" className="px-4 py-3 font-medium">
                              Team
                            </th>
                            <th scope="col" className="px-4 py-3 font-medium">
                              Pos
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              Salary
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              Proj FP
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {slate.players.map((p) => (
                            <tr
                              key={p.id}
                              className="border-b border-titanium/60 last:border-0"
                            >
                              <td className="px-4 py-2.5 font-semibold text-ion-white">
                                {p.name}
                              </td>
                              <td className="px-4 py-2.5 font-mono text-xs text-ion-2">
                                {p.team}
                              </td>
                              <td className="px-4 py-2.5 font-mono text-xs text-ion-1">
                                {p.positions.join("/")}
                              </td>
                              <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                ${p.salary.toLocaleString()}
                              </td>
                              <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                {p.projection.toFixed(1)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </section>
            )}

            {slate.stage3Projections.length > 0 && (
              <section className="px-4 pb-6 sm:px-6 lg:px-8">
                <div className="mx-auto max-w-5xl">
                  <div className="surface-card overflow-hidden">
                    <div className="border-b border-titanium px-4 py-3 sm:px-5">
                      <h2 className="text-lg font-semibold text-ion-white">
                        Active Rotation Stat Projections
                      </h2>
                      <p className="mt-1 text-xs text-ion-2 tabular-nums">
                        Top {Math.min(30, slate.stage3Projections.length)} of{" "}
                        {slate.stage3Projections.length} active rotation
                        players ranked by projected DraftKings fantasy points.
                      </p>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[680px] text-left text-sm">
                        <thead>
                          <tr className="border-b border-titanium font-mono text-[11px] uppercase tracking-wider text-ion-2">
                            <th scope="col" className="px-4 py-3 font-medium">
                              Player
                            </th>
                            <th scope="col" className="px-4 py-3 font-medium">
                              Matchup
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              Min
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              PTS
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              REB
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              AST
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              3PM
                            </th>
                            <th
                              scope="col"
                              className="px-4 py-3 text-right font-medium"
                            >
                              DK FP
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {slate.stage3Projections.slice(0, 30).map((p) => (
                            <tr
                              key={p.id}
                              className="border-b border-titanium/60 last:border-0"
                            >
                              <td className="px-4 py-2.5 font-semibold text-ion-white">
                                {p.name}{" "}
                                <span className="font-mono text-[11px] font-normal text-ion-2">
                                  ({p.team})
                                </span>
                              </td>
                              <td className="px-4 py-2.5 font-mono text-xs text-ion-2">
                                {p.matchup}
                              </td>
                              <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                {p.expectedMinutes.toFixed(1)}
                              </td>
                              <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                {p.pts.toFixed(1)}
                              </td>
                              <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                {p.reb.toFixed(1)}
                              </td>
                              <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                {p.ast.toFixed(1)}
                              </td>
                              <td className="px-4 py-2.5 text-right tabular-nums text-ion-1">
                                {p.fg3m.toFixed(1)}
                              </td>
                              <td className="px-4 py-2.5 text-right font-semibold tabular-nums text-plasma">
                                {p.dkFantasyPts.toFixed(1)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </section>
            )}

            {featuredLineup && (
              <section className="px-4 pb-24 sm:px-6 lg:px-8">
                <div className="mx-auto max-w-5xl">
                  <div className="surface-card p-5 sm:p-6">
                    <h2 className="text-lg font-semibold text-ion-white">
                      Classic Lineup ({featuredLineup.lineupId})
                    </h2>
                    <p className="mt-1 text-sm leading-relaxed text-ion-1">
                      Roster eligibility and salary cap check across{" "}
                      {NBA_LINEUP_SIZE} DraftKings Classic slots with all
                      inactive players filtered out.
                    </p>
                    <ul className="mt-4 grid gap-2 sm:grid-cols-2">
                      {featuredLineup.players.map((p) => (
                        <li
                          key={p.id}
                          className="flex items-center justify-between gap-3 rounded-xl border border-titanium bg-void/60 px-3 py-2"
                        >
                          <span className="text-sm font-semibold text-ion-white">
                            {p.name}{" "}
                            <span className="font-mono text-[11px] font-normal text-ion-2">
                              {p.team} | {p.positions.join("/")}
                            </span>
                          </span>
                          <span className="font-mono text-xs tabular-nums text-ion-2">
                            ${p.salary.toLocaleString()} |{" "}
                            {p.projection.toFixed(1)} FP
                          </span>
                        </li>
                      ))}
                    </ul>
                    <div className="mt-4 rounded-xl border border-titanium bg-void/60 px-4 py-3">
                      <p className="text-sm font-semibold text-ion-white">
                        Roster Check:{" "}
                        <span
                          className={
                            featuredLineup.validation.valid
                              ? "text-ion-blue"
                              : "text-plasma"
                          }
                        >
                          {featuredLineup.validation.valid
                            ? "VALID"
                            : "INVALID"}
                        </span>
                      </p>
                      <p className="mt-1 font-mono text-xs tabular-nums text-ion-2">
                        salary ${featuredLineup.totalSalary.toLocaleString()} /
                        ${NBA_SALARY_CAP.toLocaleString()} | proj{" "}
                        {featuredLineup.projectedFpts.toFixed(1)} FP
                      </p>
                    </div>
                    <div className="mt-6 flex flex-wrap justify-center gap-3">
                      <Link href="/fantasy" className="btn btn-ghost">
                        Fantasy home
                      </Link>
                      <Link href="/ev" className="btn btn-ghost">
                        Live Price Gaps
                      </Link>
                    </div>
                  </div>
                </div>
              </section>
            )}
          </>
        )}
      </main>

      <Footer />
    </div>
  );
}
