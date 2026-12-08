import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Week13XrayLab } from "@/components/matchups/week13-xray-lab";
import { WEEK13_XRAY_GAMES } from "@/lib/matchups/week13-xray-snapshot";
import matchupHubsSnapshot from "@/lib/matchups/matchup-hubs-snapshot.json";
import type { MatchupHubSnapshot } from "@/lib/matchups/matchup-hubs-types";
import { loadPublicNflPostgameFeed, isSlateGameKickedOff, WEEK12_FINAL_RESULTS, WEEK12_SUNDAY_ONLY_GAMES, WEEK13_FINAL_RESULTS, WEEK13_MNF_MATCHUP, WEEK13_SCHEDULE, WEEK13_TNF_MATCHUP } from "@/lib/nfl-postgame/public-feed";

export const revalidate = 300;

const MATCHUP_HUBS = matchupHubsSnapshot as unknown as MatchupHubSnapshot;

function findMatchupHubSlug(awayName: string, homeName: string): string | null {
  const aw = awayName.trim().toLowerCase();
  const hm = homeName.trim().toLowerCase();
  const hit = MATCHUP_HUBS.games.find(
    (g) => g.awayName.toLowerCase() === aw && g.homeName.toLowerCase() === hm,
  );
  return hit ? hit.slug : null;
}

export const metadata: Metadata = {
  title: { absolute: "2026 NFL Matchups & Scores | Galaxy Sports Edge" },
  description:
    "Live 2026 NFL weekly matchup schedule, kickoff windows, weather and injury links, and archived completed final scores.",
  alternates: { canonical: "/matchups" },
};

const WEEK12_FINAL_SCORES = WEEK12_FINAL_RESULTS;

export default async function MatchupsPage(): Promise<JSX.Element> {
  const feed = await loadPublicNflPostgameFeed();
  const completedCount = feed.week11Games.filter((g) =>
    g.status.toUpperCase().includes("FINAL"),
  ).length;
  const isMnfPhase = feed.activeSlate.phase === "WEEK_11_MNF";
  const isWeek13Phase = feed.activeSlate.phase === "WEEK_13";
  const isFutureSlate = feed.activeSlate.phase === "FUTURE_SLATE";
  // Page-level clock for schedule badges. revalidate=300 keeps this within 5
  // minutes of truth; the badge only ever claims "kicked off", never a score.
  const now = new Date();
  const holidayFinals = feed.week12HolidayGames.filter((g) => WEEK12_FINAL_SCORES[g.matchup]);
  const heroSubtitle = isMnfPhase
    ? "Official Week 11 completed finals, the Monday Night Football matchup, and the upcoming Week 12 Holiday & Thanksgiving schedule."
    : isWeek13Phase
      ? `${feed.activeSlate.headline}. The verified Week 13 game cards are above; the Week 12 holiday and Sunday finals stay archived below.`
      : isFutureSlate
        ? `${feed.activeSlate.headline}. The Week 12 holiday and Sunday finals stay archived below.`
        : `Week 12 holiday finals (${holidayFinals.length}/${feed.week12HolidayGames.length} recorded), the full Week 12 Sunday and Monday Night schedule, and archived Week 11 finals.`;
  const boardEyebrow = isWeek13Phase
    ? `${feed.season} NFL Slate | Week 13 Board & Week 12 Finals`
    : isFutureSlate
      ? `${feed.season} NFL Slate | Week ${feed.activeSlate.week} Board & Week 12 Finals`
      : `${feed.season} NFL Slate | Week 12 Board & Finals`;
  const slateStat = isMnfPhase
    ? `${completedCount} Week 11 finals recorded`
    : isWeek13Phase
      ? `${Object.keys(WEEK12_FINAL_SCORES).length} Week 12 holiday finals recorded | Week 13: ${feed.activeSlate.games.length || WEEK13_SCHEDULE.length} games | TNF ${WEEK13_TNF_MATCHUP} & MNF ${WEEK13_MNF_MATCHUP}`
      : isFutureSlate
        ? feed.activeSlate.games.length > 0
          ? `${Object.keys(WEEK12_FINAL_SCORES).length} Week 12 holiday finals recorded | Week ${feed.activeSlate.week}: ${feed.activeSlate.games.length} matchups | ${feed.activeSlate.summary}`
          : `${Object.keys(WEEK12_FINAL_SCORES).length} Week 12 holiday finals recorded | Week ${feed.activeSlate.week} kickoff times post once ESPN confirms the slate`
        : `${Object.keys(WEEK12_FINAL_SCORES).length} Week 12 holiday finals recorded | Week 12 Sunday: ${WEEK12_SUNDAY_ONLY_GAMES.length} games | MNF CAR @ TB`;

  return (
    <div className="min-h-screen bg-carbon text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl space-y-10 px-5 py-12 sm:px-8">
        <header className="border-b border-mineral pb-8">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-plasma">
            {boardEyebrow}
          </p>
          <h1 className="mt-3 font-display text-4xl uppercase tracking-tight sm:text-5xl">
            NFL Matchups
          </h1>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ion-1">
            {heroSubtitle} Paid card selections remain behind member access on the packages
            board.
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 font-mono text-[11px] text-ion-2">
            <span>Updated: {feed.asOf}</span>
            <span>{slateStat}</span>
            <Link href="/standings" className="text-plasma hover:text-ion-white">
              Standings -&gt;
            </Link>
            <Link href="/api/context" className="text-plasma hover:text-ion-white">
              Weather &amp; Injuries
            </Link>
            <Link href="/codex" className="text-plasma hover:text-ion-white">
              How It Works
            </Link>
          </div>
        </header>

        {/* Week 13 Interactive Public Matchup X-Ray & Edge Lab */}
        {isWeek13Phase ? <Week13XrayLab games={WEEK13_XRAY_GAMES} /> : null}

        {/* Active Slate Banner */}
        <section className="rounded-xl border border-mineral bg-eclipse p-6">
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
            {feed.activeSlate.eyebrow}
          </p>
          <h2 className="mt-2 font-display text-2xl uppercase tracking-tight text-ion-white">
            {feed.activeSlate.headline}
          </h2>
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ion-1">
            {feed.activeSlate.summary}
          </p>
          {feed.activeSlate.games.length === 0 ? (
            <p className="mt-5 text-sm leading-relaxed text-ion-1">
              Verified kickoff times post here as soon as ESPN confirms the slate.
            </p>
          ) : (
          <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {feed.activeSlate.games.map((game) => {
              const completed =
                feed.completedResultsByMatchup?.[game.matchup] ??
                (isWeek13Phase
                  ? WEEK13_FINAL_RESULTS[game.matchup]
                  : !isMnfPhase
                    ? WEEK12_FINAL_SCORES[game.matchup]
                    : undefined);
              const hubSlug = findMatchupHubSlug(game.away, game.home);
              return (
                <div
                  key={`${game.date}-${game.matchup}`}
                  className="border border-mineral bg-carbon/80 p-4"
                >
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.14em] text-ion-2">
                    <span>{game.label}</span>
                    <span>
                      {game.day} {game.date}
                    </span>
                  </div>
                  <p className="mt-2 text-base font-semibold text-ion-white">
                    {game.away} @ {game.home}
                  </p>
                  {completed ? (
                    <p className="mt-1 font-mono text-xs text-verify">
                      FINAL | {completed.scoreLine} ({completed.margin})
                    </p>
                  ) : (
                    <p className="mt-1 font-mono text-xs text-plasma">
                      {game.matchup} | {game.timeEt}
                    </p>
                  )}
                  {hubSlug ? (
                    <Link
                      href={`/nfl/matchups/${hubSlug}`}
                      className="mt-3 inline-block font-mono text-[11px] uppercase tracking-[0.12em] text-plasma hover:text-ion-white"
                    >
                      Matchup Breakdown &amp; Odds -&gt;
                    </Link>
                  ) : null}
                </div>
              );
            })}
          </div>
          )}
        </section>

        {/* Week 12 Holiday Slate: Thanksgiving Finals & Black Friday */}
        <section className="space-y-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-3">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
                Week 12 Scoreboard
              </p>
              <h2 className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white">
                Week 12 Holiday Slate &amp; Finals
              </h2>
            </div>
            <span className="font-mono text-[11px] text-ion-2">Nov 25 - Nov 27, 2026</span>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {feed.week12HolidayGames.map((game) => {
              const completed = !isMnfPhase ? WEEK12_FINAL_SCORES[game.matchup] : undefined;
              return (
                <div
                  key={`w12-${game.date}-${game.matchup}`}
                  className="border border-mineral bg-eclipse/60 p-5"
                >
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.16em] text-plasma">
                    <span>{game.label}</span>
                    <span
                      className={`inline-flex rounded border px-1.5 py-0.5 ${
                        completed
                          ? "border-verify/40 bg-verify/10 text-verify"
                          : "border-plasma/40 bg-plasma/10 text-plasma"
                      }`}
                    >
                      {completed ? "FINAL" : `${game.day} | ${game.date}`}
                    </span>
                  </div>
                  <p className="mt-2 text-lg font-semibold text-ion-white">
                    {game.away} @ {game.home}
                  </p>
                  {completed ? (
                    <p className="mt-1 font-mono text-xs text-verify">
                      {completed.scoreLine} | {completed.margin}
                    </p>
                  ) : (
                    <p className="mt-1 font-mono text-xs text-ion-2">
                      {game.matchup} | {game.timeEt}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* Week 12 Sunday + Monday Night Schedule */}
        <section className="space-y-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-3">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
                Week 12 Sunday &amp; MNF
              </p>
              <h2 className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white">
                Week 12 Sunday Slate &amp; Monday Night Football
              </h2>
            </div>
            <span className="font-mono text-[11px] text-ion-2">
              {feed.week12SundayGames.length} games | Nov 29 - Nov 30, 2026
            </span>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {feed.week12SundayGames.map((game) => {
              const kickedOff = isSlateGameKickedOff(game, now);
              return (
                <div
                  key={`w12sun-${game.date}-${game.matchup}`}
                  className="border border-mineral bg-eclipse/60 p-5"
                >
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.16em] text-plasma">
                    <span>{game.label}</span>
                    <span
                      className={`inline-flex rounded border px-1.5 py-0.5 ${
                        kickedOff
                          ? "border-plasma/60 bg-plasma/15 text-plasma"
                          : "border-plasma/40 bg-plasma/10 text-plasma"
                      }`}
                    >
                      {kickedOff ? "KICKED OFF" : `${game.day} | ${game.date}`}
                    </span>
                  </div>
                  <p className="mt-2 text-lg font-semibold text-ion-white">
                    {game.away} @ {game.home}
                  </p>
                  <p className="mt-1 font-mono text-xs text-ion-2">
                    {game.matchup} | {game.timeEt}
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        {/* Week 11 Completed Finals Archive */}
        <section className="space-y-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-3">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-ion-2">
                {isMnfPhase ? "Week 11 Active" : "Week 11 Archive"}
              </p>
              <h2 className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white">
                Week 11 Finals &amp; Monday Night Football
              </h2>
            </div>
            <span className="font-mono text-[11px] text-ion-2">
              {feed.week11Games.length} games
            </span>
          </div>

          <div className="overflow-x-auto border border-mineral bg-eclipse/60">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">
                2026 NFL Week 11 completed final scores and Monday Night Football matchup
              </caption>
              <thead className="border-b border-mineral bg-eclipse font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
                <tr>
                  <th scope="col" className="px-3 py-3">Day</th>
                  <th scope="col" className="px-3 py-3">Date</th>
                  <th scope="col" className="px-3 py-3">Kickoff (ET)</th>
                  <th scope="col" className="px-3 py-3">Visitor</th>
                  <th scope="col" className="px-3 py-3 text-right">Pts</th>
                  <th scope="col" className="px-3 py-3">Home</th>
                  <th scope="col" className="px-3 py-3 text-right">Pts</th>
                  <th scope="col" className="px-3 py-3">Status</th>
                  <th scope="col" className="px-3 py-3">Margin / Note</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-mineral/50 text-ion-1">
                {feed.week11Games.map((g) => {
                  const statusUpper = g.status.trim().toUpperCase();
                  const isFinal = statusUpper.includes("FINAL");
                  const isTonight = isMnfPhase && statusUpper === "MNF_TONIGHT";
                  const badgeLabel = isFinal ? "FINAL" : isTonight ? "TONIGHT" : "COMPLETED";
                  return (
                    <tr
                      key={`${g.date}-${g.visitor}-${g.home}`}
                      className="transition-colors hover:bg-eclipse"
                    >
                      <td className="px-3 py-2.5 font-mono text-xs text-ion-2">{g.day}</td>
                      <td className="px-3 py-2.5 font-mono text-xs text-ion-2 whitespace-nowrap">
                        {g.date}
                      </td>
                      <td className="px-3 py-2.5 font-mono text-xs text-ion-2 whitespace-nowrap">
                        {g.timeEt}
                      </td>
                      <td className="px-3 py-2.5 font-semibold text-ion-white whitespace-nowrap">
                        {g.visitor}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono tabular-nums text-ion-white">
                        {g.visitorPts !== null ? g.visitorPts : "-"}
                      </td>
                      <td className="px-3 py-2.5 font-semibold text-ion-white whitespace-nowrap">
                        {g.home}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono tabular-nums text-ion-white">
                        {g.homePts !== null ? g.homePts : "-"}
                      </td>
                      <td className="px-3 py-2.5">
                        <span
                          className={`inline-flex rounded border px-2 py-0.5 font-mono text-[10px] uppercase ${
                            isFinal
                              ? "border-verify/40 bg-verify/10 text-verify"
                              : "border-plasma/40 bg-plasma/10 text-plasma"
                          }`}
                        >
                          {badgeLabel}
                        </span>
                      </td>
                      <td className="px-3 py-2.5 font-mono text-xs text-ion-2 whitespace-nowrap">
                        {g.resultMargin}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        <div className="flex flex-wrap items-center justify-between gap-4 border-t border-mineral pt-6">
          <RiskDisclosure variant="compact" />
          <Link
            href="/packages"
            className="font-mono text-xs uppercase tracking-[0.14em] text-plasma hover:text-ion-white"
          >
            View Member Packages -&gt;
          </Link>
        </div>
      </main>
      <Footer />
    </div>
  );
}
