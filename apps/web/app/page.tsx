import type { Metadata } from "next";
import { jsonLdScript } from "@/lib/seo/json-ld";
import { SITE_URL } from "@/lib/seo/site-url";
import { buildGlobalSearchAndAiJsonLd } from "@/lib/seo/ai-agent-and-search-seo";
import { RedlineWorld } from "@/components/redline/redline-world";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Footer } from "@/components/ui/footer";
import { orderPacksForStorefront, upcomingOnly } from "@/components/packages/storefront-order";
import { TWO_DOOR_PACK_OFFERS } from "@/lib/packages/two-door-offers";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";
import { applyStorefrontPackCopy } from "@/lib/packages/slate-aware-copy";
import { getActiveUpcomingWriteups } from "@/lib/writeups/coach-writeup-engine";
import { isPagePublic } from "@/lib/launch/internal-surface-fence";
import { loadDoctrineBoard } from "@/lib/board/doctrine-loader";
import { DoctrineBoardView } from "@/components/board/doctrine-board";
import { MatchupAndToolDirectory } from "@/components/seo/MatchupAndToolDirectory";
import { WeatherNextHomepageBlock } from "@/components/weather/weathernext-homepage-block";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "Galaxy Sports Edge | Week 13 NFL Board & Live Price Gaps" },
  description:
    "Live +EV PrizePicks & Underdog scanner, selective Week 13 NFL Sniper card (3-8 plays/wk), DraftKings DFS lineups, stadium weather, and public ledger.",
  openGraph: {
    title: "Galaxy Sports Edge | Week 13 NFL Board & Live Price Gaps",
    description:
      "Live +EV PrizePicks & Underdog scanner, Week 13 NFL Sniper card, DraftKings DFS lineups, and public graded record.",
    url: "https://www.galaxysportsedge.com",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=home&v=20261203-sun",
        width: 1200,
        height: 630,
        alt: "Galaxy Sports Edge Week 13 NFL Board",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Galaxy Sports Edge | Week 13 NFL Board & Live Price Gaps",
    description:
      "Live +EV PrizePicks & Underdog scanner, Week 13 NFL Sniper card, DraftKings DFS lineups, and public graded record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=home&v=20261203-sun"],
  },
};

/**
 * Trust destinations carried by the responsible close. The RedlineWorld field
 * owns the whole first viewport, so these are the homepage's only route to the
 * methodology, the responsible-play help, the revenue disclosure, the public
 * record, and the price list. Dropping one removes it from the front door.
 */
const TRUST_LINKS = [
  { label: "Week 13 Matchups", href: "/matchups" },
  { label: "How it works", href: "/methodology" },
  { label: "Responsible play", href: "/responsible-play" },
  { label: "How we make money", href: "/how-we-make-money" },
  { label: "Accountability", href: "/accountability" },
  { label: "Plans and pricing", href: "/pricing" },
] as const;

export default async function HomePage(): Promise<JSX.Element> {
  // Homepage pack surface = the live Whop two-door offers (no legacy Stripe
  // catalog copy on the front door). orderPacksForStorefront drops
  // forSale: false offers and puts the full-slate pack first.
  const packs = applyStorefrontPackCopy(orderPacksForStorefront(TWO_DOOR_PACK_OFFERS));
  const gate = await getStage5GateStatus();
  const writeups = upcomingOnly(getActiveUpcomingWriteups());
  // STALENESS_LAW (WP-5): the front door carries the same two-doctrines board
  // as /board and /picks. PASS-only is a proud state, never an error page.
  const doctrine = await loadDoctrineBoard();
  const homeJsonLd = jsonLdScript(
    buildGlobalSearchAndAiJsonLd(SITE_URL, { omitOrganization: true, omitFaq: true }),
  );
  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: homeJsonLd }}
      />
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:border focus:border-plasma focus:bg-carbon focus:px-4 focus:py-2 focus:font-mono focus:text-xs focus:text-ion-white focus:outline-none focus:ring-2 focus:ring-plasma"
      >
        Skip to board &amp; slate packs
      </a>
      <main id="main-content" className="relative min-h-screen">
        <RedlineWorld packs={packs} writeups={writeups} initialStage={2} checkoutEnabled={gate.checkoutEnabled} />
        <WeatherNextHomepageBlock />
        <section
          id="doctrine-board"
          data-testid="homepage-doctrine-board"
          aria-label="Doctrine board: plays and passes"
          className="relative z-10 border-t border-mineral bg-carbon px-6 py-16 text-ion-white"
        >
          <div className="mx-auto max-w-5xl">
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-plasma">
              Galaxy Picks - Plays and Passes
            </p>
            <div className="mt-6">
              <DoctrineBoardView board={doctrine} compact />
            </div>
          </div>
        </section>
        <section
          id="responsible-close"
          data-testid="homepage-responsible-close"
          aria-label="Responsible intelligence and disclosure"
          className="relative z-10 border-t border-mineral bg-carbon px-6 py-16 text-ion-white"
        >
          <div className="mx-auto max-w-5xl">
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-plasma">
              Close / Responsible Intelligence
            </p>
            <h2 className="mt-4 font-display text-3xl uppercase tracking-tight sm:text-4xl">
              The math can point. The decision stays yours.
            </h2>
            <p className="mt-4 max-w-2xl text-sm leading-relaxed text-ion-2">
              Every number on this page is a probability, not a promise. The engine
              reads the field and prices the risk. The stake, the pass, and the
              decision stay with you.
            </p>
            <RiskDisclosure variant="card" includePastPerformance className="mt-8" />
            <nav aria-label="Trust and disclosure" className="mt-8 flex flex-wrap gap-x-6 gap-y-3">
              {TRUST_LINKS.map(({ label, href }) => (
                <a
                  key={href}
                  href={isPagePublic(href) ? href : "/engine"}
                  className="font-mono text-[10px] uppercase tracking-[0.14em] text-ion-2 transition-colors hover:text-plasma focus:outline-none focus:ring-2 focus:ring-plasma"
                >
                  {label}
                </a>
              ))}
            </nav>
            <MatchupAndToolDirectory />
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
