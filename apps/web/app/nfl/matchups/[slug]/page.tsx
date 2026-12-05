import type { Metadata } from "next";
import Link from "next/link";
import Script from "next/script";
import { notFound } from "next/navigation";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { jsonLdScript } from "@/lib/seo/json-ld";
import { SITE_URL } from "@/lib/seo/site-url";
import { resolveEligibleBooksForRegion } from "@/lib/affiliate/affiliates";
import type { MatchupHubGame, MatchupHubSnapshot } from "@/lib/matchups/matchup-hubs-types";
import snapshotJson from "@/lib/matchups/matchup-hubs-snapshot.json";
import { MatchupEditorialBlocks } from "@/components/matchups/matchup-editorial-blocks";
import { MatchupH2HCard } from "@/components/matchups/matchup-h2h-card";
import { MatchupTrendsAccordion } from "@/components/matchups/matchup-trends-accordion";
import { MatchupBestOddsCalculator } from "@/components/matchups/matchup-best-odds-calculator";
import { MatchupContextualStandings } from "@/components/matchups/matchup-contextual-standings";
import { PopularBonusesCard } from "@/components/matchups/popular-bonuses-card";

export const dynamic = "force-dynamic";

const SNAPSHOT = snapshotJson as unknown as MatchupHubSnapshot;

function findGameBySlug(slug: string): MatchupHubGame | null {
  const clean = slug.trim().toLowerCase();
  return SNAPSHOT.games.find((g) => g.slug === clean) ?? null;
}

export function generateStaticParams(): Array<{ slug: string }> {
  return SNAPSHOT.games.map((g) => ({ slug: g.slug }));
}

interface PageProps {
  readonly params: { readonly slug: string };
}

export function generateMetadata({ params }: PageProps): Metadata {
  const game = findGameBySlug(params.slug);
  if (!game) {
    return { title: { absolute: "Matchup Not Found | Galaxy Sports Edge" } };
  }
  const title = `${game.awayName} vs ${game.homeName} Prediction, Odds & Matchup Breakdown | Week ${game.week} NFL`;
  const description = `${game.awayName} at ${game.homeName} (${game.season} Week ${game.week}). ${game.editorial.featuredEdge.selectionCallout} (${game.editorial.featuredEdge.oddsPrice}), H2H series history, historical trends, and payout calculator.`;
  return {
    title: { absolute: title },
    description: description.slice(0, 300),
    alternates: { canonical: `/nfl/matchups/${game.slug}` },
    openGraph: {
      title,
      description: description.slice(0, 300),
      url: `${SITE_URL}/nfl/matchups/${game.slug}`,
      type: "article",
    },
  };
}

function buildPageJsonLd(game: MatchupHubGame): Array<Record<string, unknown>> {
  const canonicalUrl = `${SITE_URL}/nfl/matchups/${game.slug}`;
  const sportsEvent = {
    "@context": "https://schema.org",
    "@type": "SportsEvent",
    name: `${game.awayName} vs ${game.homeName}`,
    sport: "NFL",
    startDate: game.kickoffUtc,
    eventStatus:
      game.status === "FINAL"
        ? "https://schema.org/EventCompleted"
        : "https://schema.org/EventScheduled",
    location: {
      "@type": "Place",
      name: game.venue,
    },
    competitor: [
      { "@type": "SportsTeam", name: game.awayName },
      { "@type": "SportsTeam", name: game.homeName },
    ],
    url: canonicalUrl,
  };

  const breadcrumbList = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      {
        "@type": "ListItem",
        position: 1,
        name: "Matchups",
        item: `${SITE_URL}/matchups`,
      },
      {
        "@type": "ListItem",
        position: 2,
        name: `${game.awayName} vs ${game.homeName}`,
        item: canonicalUrl,
      },
    ],
  };

  const faqPage = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: [
      {
        "@type": "Question",
        name: `Who are the starting quarterbacks in ${game.awayName} vs ${game.homeName}?`,
        acceptedAnswer: {
          "@type": "Answer",
          text: `${game.awayQb1} starts for the ${game.awayName} against ${game.homeQb1} for the ${game.homeName}.`,
        },
      },
      {
        "@type": "Question",
        name: `What are the spread and total odds for ${game.awayName} vs ${game.homeName}?`,
        acceptedAnswer: {
          "@type": "Answer",
          text: `${game.bestOdds.bookmaker} lists ${game.awayTeam} ${game.bestOdds.spread.awayLine} (${game.bestOdds.spread.awayOdds}) and ${game.homeTeam} ${game.bestOdds.spread.homeLine} (${game.bestOdds.spread.homeOdds}) with a total of ${game.bestOdds.total.line}.`,
        },
      },
      {
        "@type": "Question",
        name: `What is the head-to-head record between ${game.awayName} and ${game.homeName}?`,
        acceptedAnswer: {
          "@type": "Answer",
          text: `Across ${game.h2h.totalMeetings} recorded meetings since 1999, ${game.awayName} hold ${game.h2h.awayWins} wins and ${game.homeName} hold ${game.h2h.homeWins} wins.${game.h2h.latestMeeting ? ` Latest result: ${game.h2h.latestMeeting.summary}` : ""}`,
        },
      },
    ],
  };

  return [sportsEvent, breadcrumbList, faqPage];
}

const ANCHOR_ITEMS: ReadonlyArray<{ readonly href: string; readonly label: string }> = [
  { href: "#prediction", label: "Prediction" },
  { href: "#trends", label: "Trends" },
  { href: "#h2h", label: "H2H" },
  { href: "#standings", label: "Standings" },
  { href: "#odds", label: "Odds" },
];

export default function NflMatchupHubPage({ params }: PageProps): JSX.Element {
  const game = findGameBySlug(params.slug);
  if (!game) {
    notFound();
  }

  const activePartnerBooks = resolveEligibleBooksForRegion("US", null);
  const jsonLdBlocks = buildPageJsonLd(game);

  return (
    <div className="min-h-screen bg-carbon text-ion-white">
      {jsonLdBlocks.map((block, idx) => (
        <Script
          key={`jsonld-${game.slug}-${idx}`}
          id={`jsonld-matchup-${game.slug}-${idx}`}
          type="application/ld+json"
        >
          {jsonLdScript(block)}
        </Script>
      ))}

      <Nav />

      <main id="main-content" className="mx-auto max-w-6xl space-y-8 px-5 py-10 sm:px-8">
        {/* Breadcrumb & Hero */}
        <header className="space-y-5 border-b border-mineral pb-8">
          <nav aria-label="Breadcrumb" className="font-mono text-xs text-ion-2">
            <Link href="/matchups" className="text-plasma hover:text-ion-white">
              NFL Matchups
            </Link>
            <span className="mx-2">/</span>
            <span className="text-ion-1">
              {game.awayName} vs {game.homeName}
            </span>
          </nav>

          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="font-mono text-xs uppercase tracking-[0.2em] text-plasma">
                {game.season} NFL Week {game.week} · {game.weekday} {game.gameday} ·{" "}
                {game.gametimeEt} ET
              </p>
              <h1 className="mt-2 font-display text-3xl uppercase tracking-tight sm:text-5xl">
                {game.awayName} vs {game.homeName}
              </h1>
              <p className="mt-2 font-mono text-xs text-ion-2">
                {game.venue} · {game.awayTeam} ({game.editorial.awayOverview.splits.overall}) vs{" "}
                {game.homeTeam} ({game.editorial.homeOverview.splits.overall})
              </p>
            </div>

            {game.finalScore ? (
              <div className="rounded-lg border border-verify/40 bg-verify/10 px-4 py-3 font-mono">
                <div className="text-[10px] uppercase tracking-[0.16em] text-verify">
                  Final Score
                </div>
                <div className="mt-1 text-lg font-bold text-ion-white">
                  {game.finalScore.scoreLine}
                </div>
              </div>
            ) : (
              <div className="rounded-lg border border-plasma/40 bg-eclipse px-4 py-3 font-mono">
                <div className="text-[10px] uppercase tracking-[0.16em] text-plasma">
                  Current Market Line
                </div>
                <div className="mt-1 text-sm font-semibold text-ion-white">
                  {game.awayTeam} {game.bestOdds.spread.awayLine} | O/U {game.bestOdds.total.line}
                </div>
              </div>
            )}
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 font-mono text-xs">
            <div className="rounded border border-mineral bg-eclipse px-3 py-2.5">
              <span className="text-ion-2">{game.awayTeam} QB1: </span>
              <span className="font-semibold text-ion-white">{game.awayQb1}</span>
            </div>
            <div className="rounded border border-mineral bg-eclipse px-3 py-2.5">
              <span className="text-ion-2">{game.homeTeam} QB1: </span>
              <span className="font-semibold text-ion-white">{game.homeQb1}</span>
            </div>
            <div className="rounded border border-mineral bg-eclipse px-3 py-2.5">
              <span className="text-ion-2">Moneyline: </span>
              <span className="font-semibold text-ion-white">
                {game.awayTeam} {game.bestOdds.moneyline.awayOdds} / {game.homeTeam}{" "}
                {game.bestOdds.moneyline.homeOdds}
              </span>
            </div>
            <div className="rounded border border-mineral bg-eclipse px-3 py-2.5">
              <span className="text-ion-2">Implied Total: </span>
              <span className="font-semibold text-ion-white">
                {game.awayTeam} {game.bestOdds.teamTotals.awayLine} / {game.homeTeam}{" "}
                {game.bestOdds.teamTotals.homeLine}
              </span>
            </div>
          </div>
        </header>

        {/* Sticky Anchor Nav */}
        <nav
          aria-label="Matchup Sections"
          className="sticky top-2 z-20 flex flex-wrap items-center gap-2 rounded-lg border border-mineral bg-eclipse/95 px-4 py-2.5 backdrop-blur"
        >
          {ANCHOR_ITEMS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="rounded border border-mineral bg-carbon/80 px-3 py-1 font-mono text-xs uppercase tracking-[0.14em] text-ion-1 transition-colors hover:border-plasma hover:text-ion-white"
            >
              {item.label}
            </a>
          ))}
        </nav>

        <MatchupEditorialBlocks
          editorial={game.editorial}
          awayTeam={game.awayTeam}
          homeTeam={game.homeTeam}
        />

        <MatchupTrendsAccordion categories={game.bettingTrends} />

        <MatchupH2HCard
          h2h={game.h2h}
          awayName={game.awayName}
          homeName={game.homeName}
          awayColor={game.awayColors[0]}
          homeColor={game.homeColors[0]}
        />

        <MatchupContextualStandings slices={game.contextualStandings} />

        <MatchupBestOddsCalculator
          bestOdds={game.bestOdds}
          awayTeam={game.awayTeam}
          homeTeam={game.homeTeam}
          gameSlug={game.slug}
          activePartnerBooks={activePartnerBooks}
        />

        <PopularBonusesCard books={activePartnerBooks} />

        <div className="flex flex-wrap items-center justify-between gap-4 border-t border-mineral pt-6">
          <RiskDisclosure variant="compact" />
          <div className="flex items-center gap-4 font-mono text-xs uppercase tracking-[0.14em]">
            <Link href="/matchups" className="text-ion-2 hover:text-ion-white">
              All Matchups
            </Link>
            <Link href="/packages" className="text-plasma hover:text-ion-white">
              Member Packages -&gt;
            </Link>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
