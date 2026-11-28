import type { Metadata } from "next";
import { RedlineWorld } from "@/components/redline/redline-world";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Footer } from "@/components/ui/footer";
import { orderPacksForStorefront, upcomingOnly } from "@/components/packages/storefront-order";
import { LIVE_PACKAGE_CATALOG } from "@/lib/packages/catalog";
import { applyStorefrontPackCopy } from "@/lib/packages/slate-aware-copy";
import { getActiveUpcomingWriteups } from "@/lib/writeups/coach-writeup-engine";
import { isPagePublic } from "@/lib/launch/internal-surface-fence";
import { loadDoctrineBoard } from "@/lib/board/doctrine-loader";
import { DoctrineBoardView } from "@/components/board/doctrine-board";
import { TonightPrimetimeFastDoors } from "@/components/conversion/TonightPrimetimeFastDoors";
import { MatchupAndToolDirectory } from "@/components/seo/MatchupAndToolDirectory";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "Galaxy Sports Edge | Week 12 Sunday NFL Board & +EV Scanner" },
  description:
    "Week 12 Sunday Main Slate (Sun Nov 29) & MNF CAR @ TB Sniper card, live multi-sport +EV discrepancy scanner, $0 Free Whop War Room, and public graded ledger.",
  openGraph: {
    title: "Galaxy Sports Edge | Week 12 Sunday NFL Board & +EV Scanner",
    description:
      "$29 Standard & $39 Credit-Back Sunday Slate, $149 Rest-of-Season, $39/mo Pro Founding (code SHARP20 on memberships), $0 Free Whop War Room, and live Pick'em discrepancies on /ev.",
    url: "https://www.galaxysportsedge.com",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=home&v=20261129-sun",
        width: 1200,
        height: 630,
        alt: "Galaxy Sports Edge Week 12 Sunday NFL Board",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Galaxy Sports Edge | Week 12 Sunday NFL Board & +EV Scanner",
    description:
      "$29 Standard & $39 Credit-Back Sunday Slate, Pro Founding ($39/mo, code SHARP20 on memberships), $0 Free Whop War Room, and free live +EV discrepancies on /ev.",
    images: ["https://www.galaxysportsedge.com/api/og?page=home&v=20261129-sun"],
  },
};

/**
 * Trust destinations carried by the responsible close. The RedlineWorld field
 * owns the whole first viewport, so these are the homepage's only route to the
 * methodology, the responsible-play help, the revenue disclosure, the public
 * record, and the price list. Dropping one removes it from the front door.
 */
const TRUST_LINKS = [
  { label: "Read the methodology", href: "/methodology" },
  { label: "Responsible play", href: "/responsible-play" },
  { label: "How we make money", href: "/how-we-make-money" },
  { label: "Accountability", href: "/accountability" },
  { label: "Plans and pricing", href: "/pricing" },
] as const;

export default async function HomePage(): Promise<JSX.Element> {
  const packs = applyStorefrontPackCopy(orderPacksForStorefront(LIVE_PACKAGE_CATALOG));
  const writeups = upcomingOnly(getActiveUpcomingWriteups());
  // STALENESS_LAW (WP-5): the front door carries the same two-doctrines board
  // as /board and /picks. PASS-only is a proud state, never an error page.
  const doctrine = await loadDoctrineBoard();
  return (
    <>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:border focus:border-plasma focus:bg-carbon focus:px-4 focus:py-2 focus:font-mono focus:text-xs focus:text-ion-white focus:outline-none focus:ring-2 focus:ring-plasma"
      >
        Skip to board &amp; slate packs
      </a>
      <main id="main-content" className="relative min-h-screen">
        {/* Above-the-fold Week 12 Sunday Conversion Bar: eliminates homepage -> /packages funnel drop-off */}
        <div
          data-testid="homepage-above-fold-conversion"
          className="relative z-20 border-b border-mineral bg-carbon px-4 pb-5 pt-4 sm:px-6"
        >
          <div className="mx-auto max-w-5xl">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-mono uppercase tracking-[0.18em] text-gse-cyan">
                Galaxy Sports Edge · Week 12 Sunday Desk
              </span>
              <nav aria-label="Primary conversion shortcuts" className="flex flex-wrap items-center gap-4 font-mono uppercase tracking-[0.14em]">
                <a href="/packages#sunday-full-slate-pack" className="font-semibold text-gse-gold hover:text-ion-white">
                  Sunday Packs
                </a>
                <a href="/record" className="text-ion-2 hover:text-ion-white">
                  Verified Record
                </a>
                <a href="/ev" className="text-ion-2 hover:text-ion-white">
                  Free +EV Scanner
                </a>
                <a href="/pricing" className="text-ion-2 hover:text-ion-white">
                  Pricing
                </a>
              </nav>
            </div>
            <TonightPrimetimeFastDoors surface="home" />
          </div>
        </div>
        <RedlineWorld packs={packs} writeups={writeups} initialStage={2} />
        <section
          id="doctrine-board"
          data-testid="homepage-doctrine-board"
          aria-label="Doctrine board: plays and passes"
          className="relative z-10 border-t border-mineral bg-carbon px-6 py-16 text-ion-white"
        >
          <div className="mx-auto max-w-5xl">
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-plasma">
              The board / Plays and passes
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
