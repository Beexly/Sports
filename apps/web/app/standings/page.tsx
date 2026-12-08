import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { loadPublicNflPostgameFeed, type StandingsTeamRow } from "@/lib/nfl-postgame/public-feed";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "2026 NFL Standings | Galaxy Sports Edge" },
  description:
    "2026 AFC and NFC standings with division context, points scored, points allowed, and point differential.",
  alternates: { canonical: "/standings" },
};

function formatSigned(val: number): string {
  return val > 0 ? `+${val}` : String(val);
}

function standingsCopy(phase: string): {
  readonly eyebrowSuffix: string;
  readonly subtitle: string;
  readonly linkLabel: string;
} {
  if (phase === "WEEK_12_SUNDAY") {
    return {
      eyebrowSuffix: "Week 12 Sunday & MNF",
      subtitle: "2026 NFL division and conference standings",
      linkLabel: "View scores & the Week 12 Sunday schedule",
    };
  }
  if (phase === "WEEK_12_THANKSGIVING") {
    return {
      eyebrowSuffix: "Week 12 Thanksgiving & Holiday Slate",
      subtitle: "2026 NFL division and conference standings",
      linkLabel: "View Week 12 scores & upcoming schedule",
    };
  }
  if (phase === "WEEK_11_MNF") {
    return {
      eyebrowSuffix: "Entering Week 11 Monday Night Football",
      subtitle: "2026 NFL standings entering Week 11 Monday Night Football",
      linkLabel: "View Week 11 scores & upcoming schedule",
    };
  }
  if (phase === "WEEK_13") {
    return {
      eyebrowSuffix: "Week 13",
      subtitle: "2026 NFL division and conference standings",
      linkLabel: "View Week 13 schedule & Week 12 finals",
    };
  }
  return {
    eyebrowSuffix: "2026 NFL Season",
    subtitle: "2026 NFL division and conference standings",
    linkLabel: "View the current NFL schedule",
  };
}

function ConferenceStandingsTable({
  conference,
  rows,
}: {
  readonly conference: "AFC" | "NFC";
  readonly rows: readonly StandingsTeamRow[];
}): JSX.Element {
  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-3">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
            {conference} Conference
          </p>
          <h2 className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white">
            {conference} Standings
          </h2>
        </div>
        <span className="font-mono text-[11px] text-ion-2">
          Sorted by W-L%, then PD | 16 clubs
        </span>
      </div>

      <div className="overflow-x-auto border border-mineral bg-eclipse/60">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">
            {conference} 2026 NFL standings sorted by win percentage, then point differential
          </caption>
          <thead className="border-b border-mineral bg-eclipse font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            <tr>
              <th scope="col" className="px-3 py-3">#</th>
              <th scope="col" className="px-3 py-3">Team</th>
              <th scope="col" className="px-3 py-3">Division</th>
              <th scope="col" className="px-3 py-3 text-right">W</th>
              <th scope="col" className="px-3 py-3 text-right">L</th>
              <th scope="col" className="px-3 py-3 text-right">T</th>
              <th scope="col" className="px-3 py-3 text-right">PCT</th>
              <th scope="col" className="px-3 py-3 text-right">PF</th>
              <th scope="col" className="px-3 py-3 text-right">PA</th>
              <th scope="col" className="px-3 py-3 text-right">DIFF</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-mineral/50 text-ion-1">
            {rows.map((row, idx) => {
              const pdTone =
                row.pd > 0 ? "text-verify" : row.pd < 0 ? "text-alert" : "text-ion-1";
              return (
                <tr key={row.team} className="transition-colors hover:bg-eclipse">
                  <td className="px-3 py-2.5 font-mono text-xs tabular-nums text-ion-2">
                    {idx + 1}
                  </td>
                  <td className="px-3 py-2.5 font-semibold text-ion-white whitespace-nowrap">
                    {row.team}
                  </td>
                  <td className="px-3 py-2.5 text-xs text-ion-2 whitespace-nowrap">
                    {row.division}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums">{row.wins}</td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums">{row.losses}</td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums">{row.ties}</td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums text-ion-white">
                    {row.winPct}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums">{row.pf}</td>
                  <td className="px-3 py-2.5 text-right font-mono tabular-nums">{row.pa}</td>
                  <td className={`px-3 py-2.5 text-right font-mono tabular-nums ${pdTone}`}>
                    {formatSigned(row.pd)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default async function StandingsPage(): Promise<JSX.Element> {
  const feed = await loadPublicNflPostgameFeed();
  const baseCopy = standingsCopy(feed.activeSlate.phase);
  const hasActiveWeekFinals = Object.keys(feed.completedResultsByMatchup ?? {}).length > 0;
  const copy =
    feed.activeSlate.phase === "FUTURE_SLATE" && feed.activeWeek > 0
      ? {
          eyebrowSuffix: hasActiveWeekFinals
            ? `Through Week ${feed.activeWeek}`
            : `Entering Week ${feed.activeWeek}`,
          subtitle: hasActiveWeekFinals
            ? `2026 NFL division and conference standings updated through Week ${feed.activeWeek}`
            : `2026 NFL division and conference standings entering Week ${feed.activeWeek}`,
          linkLabel: `View the Week ${feed.activeWeek} NFL schedule`,
        }
      : baseCopy;

  return (
    <div className="min-h-screen bg-carbon text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl space-y-10 px-5 py-12 sm:px-8">
        <header className="border-b border-mineral pb-8">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-plasma">
            {feed.season} NFL Season | {copy.eyebrowSuffix}
          </p>
          <h1 className="mt-3 font-display text-4xl uppercase tracking-tight sm:text-5xl">
            AFC &amp; NFC Standings
          </h1>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ion-1">
            {copy.subtitle}: wins, losses, ties, win percentage, points for, points against, and
            point differential for all 32 clubs.
          </p>
          <p className="mt-2 max-w-3xl text-xs text-ion-2">
            Win-loss records and points are factual game results.
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-3 font-mono text-[11px] text-ion-2">
            <span>Feed as of: {feed.asOf}</span>
            <span>|</span>
            <Link href="/matchups" className="text-plasma hover:text-ion-white">
              {copy.linkLabel} -&gt;
            </Link>
          </div>
        </header>

        <div className="rounded-xl border border-mineral bg-eclipse/70 p-5">
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-plasma">
            {feed.activeSlate.eyebrow}
          </p>
          <p className="mt-1 text-lg font-semibold text-ion-white">{feed.activeSlate.headline}</p>
          <p className="mt-1 text-sm text-ion-1">{feed.activeSlate.summary}</p>
        </div>

        <ConferenceStandingsTable conference="AFC" rows={feed.afcStandings} />
        <ConferenceStandingsTable conference="NFC" rows={feed.nfcStandings} />

        <div className="pt-2">
          <RiskDisclosure variant="compact" />
        </div>
      </main>
      <Footer />
    </div>
  );
}
