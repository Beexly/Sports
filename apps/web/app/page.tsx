import type { Metadata } from "next";
import { RedlineWorld } from "@/components/redline/redline-world";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { Footer } from "@/components/ui/footer";
import { orderPacksForStorefront, upcomingOnly } from "@/components/packages/storefront-order";
import { LIVE_PACKAGE_CATALOG } from "@/lib/packages/catalog";
import { getActiveUpcomingWriteups } from "@/lib/writeups/coach-writeup-engine";
import { isPagePublic } from "@/lib/launch/internal-surface-fence";
import { loadDoctrineBoard } from "@/lib/board/doctrine-loader";
import { DoctrineBoardView } from "@/components/board/doctrine-board";
import { TonightPrimetimeFastDoors } from "@/components/conversion/TonightPrimetimeFastDoors";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "Galaxy Sports Edge | Week 12 Black Friday DEN @ PIT & +EV Scanner" },
  description:
    "Week 12 Black Friday DEN @ PIT (Today 3:00 PM ET Prime Video) & Sunday NFL slate, live multi-sport +EV discrepancy scanner, and plain-English pass discipline.",
  openGraph: {
    title: "Galaxy Sports Edge | Week 12 Black Friday DEN @ PIT & +EV Scanner",
    description:
      "Black Friday DEN @ PIT Pack ($14), Credit-Back Sunday Slate ($39 with code SHARP20), Rest-of-Season ($149), and free top-3 live Pick'em discrepancies on /ev.",
    url: "https://www.galaxysportsedge.com",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=home&v=20261127-bf",
        width: 1200,
        height: 630,
        alt: "Galaxy Sports Edge Black Friday & Sunday Board",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Galaxy Sports Edge | Week 12 Black Friday DEN @ PIT & +EV Scanner",
    description:
      "Black Friday DEN @ PIT ($14), Credit-Back Sunday Slate ($39, code SHARP20), Pro Founding ($39/mo), and free live +EV discrepancies on /ev.",
    images: ["https://www.galaxysportsedge.com/api/og?page=home&v=20261127-bf"],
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
  const packs = orderPacksForStorefront(LIVE_PACKAGE_CATALOG);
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
        <RedlineWorld packs={packs} writeups={writeups} initialStage={2} />
        <div className="relative z-10 border-t border-mineral bg-carbon px-6 pt-10">
          <div className="mx-auto max-w-5xl">
            <TonightPrimetimeFastDoors surface="home" />
          </div>
        </div>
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
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
