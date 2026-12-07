import Link from "next/link";
import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Reveal } from "@/components/motion/reveal";
import { FormulaPlaque } from "@/components/tools/formula-plaque";
import { HonestyNote } from "@/components/tools/honesty-note";
import { CalculatorUpgradeCta } from "@/components/tools/calculator-upgrade-cta";
import { OfferEmailCaptureBar } from "@/components/conversion/offer-email-capture-bar";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { loadPublicWeek12Board } from "@/lib/slate/week12-public-board-loader";
import { loadPublicWeek13Board } from "@/lib/slate/week13-public-board-loader";
import { LineMovementClient } from "./line-movement-client";

export const dynamic = "force-dynamic";

export function generateMetadata(): Metadata {
  const activeSlate = getActiveSlateMeta();
  return {
    title: `Line Movement Calculator & ${activeSlate.slateLabel} Book Consensus Lines`,
    description: `Free line-movement calculator plus ${activeSlate.slateLabel} NFL Book Consensus Lines and stadium weather watch. Pure arithmetic and public market context - no sharp/public split claims.`,
    alternates: { canonical: "/tools/line-movement" },
  };
}

function formatHomeSpread(homeTeam: string, spread: number | null): string {
  if (spread === null) return "N/A";
  if (spread === 0) return `${homeTeam} PK`;
  const sign = spread > 0 ? "+" : "";
  return `${homeTeam} ${sign}${spread.toFixed(1)}`;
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

export default function LineMovementPage(): JSX.Element {
  const activeSlate = getActiveSlateMeta();
  const week13Board = loadPublicWeek13Board();
  const week12Board = loadPublicWeek12Board();
  const usingWeek13Board = activeSlate.week === 13 && week13Board.games.length > 0;
  const consensusBoard = usingWeek13Board ? week13Board : week12Board;
  const isArchivedPreWeek13Fallback =
    !usingWeek13Board && activeSlate.week === 13 && week12Board.games.length > 0;

  return (
    <div className="flex min-h-screen w-full flex-col overflow-x-hidden bg-obsidian">
      <Nav />
      <main id="main-content" className="flex-1">
        <section className="px-4 py-16 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <Reveal>
              <p className="font-mono text-xs uppercase tracking-[0.18em] text-orbital-cyan">
                <Link href="/tools" className="hover:underline">
                  Free calculators
                </Link>{" "}
                / Line movement
              </p>
            </Reveal>
            <Reveal delay={80}>
              <h1 className="mt-4 font-display text-display-lg text-balance tracking-tight text-ion-white">
                Line movement
              </h1>
            </Reveal>
            <Reveal delay={150}>
              <p className="mt-4 max-w-2xl text-base leading-7 text-ion-1">
                Compare an open price to a current or closing price. The tool
                only does the arithmetic on the numbers you supply; it does not
                fetch books or claim anyone is sharp.
              </p>
            </Reveal>
          </div>
        </section>
        <section className="px-4 pb-8 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <Reveal>
              <LineMovementClient />
            </Reveal>
            <Reveal delay={80}>
              <HonestyNote className="mt-4">
                This is generic market math. It is not a Galaxy Sports Edge
                track record, not a sharp/public split, and not a betting tip.
              </HonestyNote>
            </Reveal>
          </div>
        </section>

        {/* Active Slate Book Consensus Lines & Stadium Weather Watch */}
        <section
          aria-labelledby="week12-consensus-weather-heading"
          className="px-4 py-10 sm:px-6 lg:px-8"
        >
          <div className="mx-auto max-w-5xl space-y-6">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div className="max-w-3xl">
                <p className="font-mono text-xs uppercase tracking-[0.18em] text-orbital-cyan">
                  Book Consensus Lines &amp; Weather
                </p>
                <h2
                  id="week12-consensus-weather-heading"
                  className="mt-2 font-display text-2xl font-bold text-ion-white sm:text-3xl"
                >
                  {activeSlate.slateLabel} Book Consensus Lines &amp; Stadium Weather Watch
                </h2>
                <p className="mt-2 text-sm leading-6 text-ion-1">
                  {usingWeek13Board
                    ? `Public ${activeSlate.slateLabel} schedule, stadium roof settings, and forecast wind conditions across Sunday, SNF, and MNF matchups. Reference spreads and totals display N/A where static venue snapshots omit live odds -- open /ev or check your sportsbook for current prices. Zero picks, zero win probabilities, and no betting-split claims.`
                    : isArchivedPreWeek13Fallback
                      ? `Public multi-book consensus home spreads, totals, stadium roof settings, and forecast wind conditions (archived pre-Week 13 reference snapshot shown while ${activeSlate.slateLabel} odds refresh). Informational market context only - zero picks, zero win probabilities, and no betting-split claims.`
                      : `Public multi-book consensus home spreads, totals, stadium roof settings, and forecast wind conditions across upcoming ${activeSlate.slateLabel} Sunday and MNF matchups. Informational market context only - zero picks, zero win probabilities, and no betting-split claims.`}
                </p>
              </div>
              <div className="flex flex-wrap gap-3 text-xs font-semibold">
                <Link
                  href="/stats/injuries"
                  className="inline-flex min-h-[38px] items-center rounded-lg border border-mineral bg-eclipse px-3 py-1.5 text-ion-1 transition hover:border-orbital-cyan hover:text-ion-white"
                >
                  {activeSlate.slateLabel} Injury Report -&gt;
                </Link>
                <Link
                  href="/ev"
                  className="inline-flex min-h-[38px] items-center rounded-lg border border-orbital-cyan/50 bg-orbital-cyan/10 px-3 py-1.5 text-orbital-cyan transition hover:bg-orbital-cyan hover:text-obsidian"
                >
                  Free Live /ev Scanner -&gt;
                </Link>
              </div>
            </div>

            {consensusBoard.games.length > 0 ? (
              <div
                data-testid="week12-book-consensus-table"
                className="overflow-x-auto rounded-xl border border-mineral bg-eclipse/70"
              >
                <table className="w-full min-w-[700px] text-left text-xs sm:text-sm">
                  <caption className="sr-only">
                    {activeSlate.slateLabel} Sunday and Monday Night Book Consensus Lines and stadium weather watch
                  </caption>
                  <thead className="border-b border-mineral bg-carbon/80 font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    <tr>
                      <th scope="col" className="px-4 py-3">Matchup</th>
                      <th scope="col" className="px-4 py-3">Kickoff</th>
                      <th scope="col" className="px-4 py-3 text-right">Home Spread</th>
                      <th scope="col" className="px-4 py-3 text-right">Total</th>
                      <th scope="col" className="px-4 py-3">Stadium Roof</th>
                      <th scope="col" className="px-4 py-3 text-right">Temp</th>
                      <th scope="col" className="px-4 py-3 text-right">Wind</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-mineral/70 text-ion-1">
                    {consensusBoard.games.map((game) => {
                      const isIndoor = game.environment === "indoor_dome" || game.roof === "dome";
                      const wind = game.windMph ?? 0;
                      const isElevatedWind = !isIndoor && wind >= 12;
                      return (
                        <tr
                          key={game.matchup}
                          className={`transition-colors hover:bg-carbon/60 ${
                            isElevatedWind ? "bg-caution/5" : ""
                          }`}
                        >
                          <th scope="row" className="px-4 py-3 font-semibold text-ion-white">
                            {game.awayTeam} @ {game.homeTeam}
                          </th>
                          <td className="px-4 py-3 font-mono text-xs text-ion-2">
                            {formatKickoffEt(game.commenceTimeUtc, game.weekday)}
                          </td>
                          <td className="px-4 py-3 text-right font-mono tabular-nums text-ion-white">
                            {formatHomeSpread(game.homeTeam, game.marketHomeSpread)}
                          </td>
                          <td className="px-4 py-3 text-right font-mono tabular-nums text-ion-1">
                            {game.marketTotal !== null ? game.marketTotal.toFixed(1) : "N/A"}
                          </td>
                          <td className="px-4 py-3">
                            <span className="rounded border border-mineral bg-carbon px-2 py-0.5 font-mono text-[11px] text-ion-2">
                              {isIndoor ? "Indoor Dome" : "Outdoors"}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-right font-mono tabular-nums text-ion-1">
                            {game.tempF !== null ? `${Math.round(game.tempF)} F` : "N/A"}
                          </td>
                          <td className="px-4 py-3 text-right font-mono tabular-nums">
                            {isIndoor ? (
                              <span className="text-ion-3">0 mph (Dome)</span>
                            ) : game.windMph !== null ? (
                              <span
                                className={
                                  isElevatedWind
                                    ? "inline-flex items-center gap-1.5 font-semibold text-caution"
                                    : "text-ion-1"
                                }
                              >
                                {Math.round(game.windMph)} mph
                                {isElevatedWind ? (
                                  <span className="rounded border border-caution/50 bg-caution/15 px-1.5 py-0.5 text-[10px] uppercase tracking-wider text-caution">
                                    Wind Watch
                                  </span>
                                ) : null}
                              </span>
                            ) : (
                              <span className="text-ion-3">N/A</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="rounded-xl border border-mineral bg-eclipse/40 px-4 py-4 text-sm text-ion-1">
                {activeSlate.slateLabel} Book Consensus Lines are refreshing. Enter any open and current prices in
                the calculator above to inspect implied probability shifts immediately.
              </p>
            )}

            <p className="text-xs text-ion-3">
              {usingWeek13Board
                ? `${activeSlate.slateLabel} schedule and stadium weather snapshot`
                : isArchivedPreWeek13Fallback
                  ? "Archived pre-Week 13 reference board snapshot"
                  : "Book Consensus Lines reflect multi-book reference pricing at snapshot time"}
              {consensusBoard.generatedAtUtc ? ` (${consensusBoard.generatedAtUtc})` : ""}. Always verify
              live numbers directly at your sportsbook before placing a wager.
            </p>

            <OfferEmailCaptureBar surface="line_movement" />
          </div>
        </section>

        <section className="px-4 py-12 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl">
            <FormulaPlaque
              label="Moneyline move"
              formula={"impl = 1 / decimal(odds)\nΔimpl = impl(close) − impl(open)"}
            />
            <CalculatorUpgradeCta className="mt-8" />
          </div>
        </section>
      </main>
      <RiskDisclosure />
      <Footer />
    </div>
  );
}
