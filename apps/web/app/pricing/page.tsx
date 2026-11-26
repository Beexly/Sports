import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import {
  TWO_DOOR_PACK_OFFERS,
  MEMBERSHIP_PRICING,
  FOUNDING_SEAT_COPY,
  singleSlateCheckoutAvailability,
  membershipCheckoutAvailability,
} from "@/lib/packages/two-door-offers";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { verifiedLedger, formatWlp, formatUnits } from "@/lib/ledger/verified-ledger-view";
import { PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS } from "@/lib/ledger/public-record";
import { SingleSlateCard, MembershipPlans } from "@/app/packages/_components/two-door-checkout";
import { isTerminalV2PricingEnabled } from "@/lib/pricing/terminal-v2-tiers";
import { TerminalV2PricingView } from "@/components/pricing/terminal-v2-pricing-view";
import { TonightPrimetimeFastDoors } from "@/components/conversion/TonightPrimetimeFastDoors";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Pricing & Plans | Galaxy Sports Edge" },
  description:
    "Unified Galaxy Sports Edge Whop checkout: GSE Pro Founding ($39/mo) for the live multi-sport price-gap scanner, Sniper 5 NFL desk, and DraftKings DFS cores, or auto-rotating single-slate NFL packs.",
  alternates: { canonical: "/pricing" },
  openGraph: {
    title: "GSE Plans: $14 Thanksgiving Tripleheader, $9 Showdown, $39/mo Pro | Galaxy Sports Edge",
    description:
      "72-hour upgrade credit toward $39/mo Pro Founding plus live multi-sport +EV Scanner & DraftKings DFS cores. Start free in the $0 Proof Room.",
    url: "https://www.galaxysportsedge.com/pricing",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=pricing&v=20261126-w12",
        width: 1200,
        height: 630,
        alt: "GSE Plans & Single-Slate Passes",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "GSE Plans: $14 Thanksgiving Tripleheader, $9 Showdown, $39/mo Pro",
    description:
      "1-click Whop access with 72h Pro upgrade credit and public graded ledger at /record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=pricing&v=20261126-w12"],
  },
};

export default async function PricingPage(): Promise<JSX.Element> {
  if (isTerminalV2PricingEnabled()) {
    return (
      <div className="relative min-h-screen w-full bg-[#08090C] text-[#EDE8E0]">
        <Nav />
        <main id="main-content">
          <div className="mx-auto max-w-6xl px-4 pt-8 sm:px-6 lg:px-8">
            <TonightPrimetimeFastDoors surface="pricing" />
          </div>
          <TerminalV2PricingView />
        </main>
        <Footer />
      </div>
    );
  }

  const activeSlate = getActiveSlateMeta();
  const gate = await getStage5GateStatus();
  const slateAvailability = singleSlateCheckoutAvailability();
  const membershipAvailability = membershipCheckoutAvailability();

  return (
    <div className="relative min-h-screen w-full bg-[#08090C] text-[#EDE8E0]">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
        <header className="border-b border-[#252833] pb-10 text-center">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#FF4D2E]">
            {activeSlate.slateLabel} Active · Official Ledger {formatWlp(verifiedLedger.official.wlp)} ·{" "}
            {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u ({formatUnits(verifiedLedger.official.units.total)} weighted) ·{" "}
            <Link href="/record" className="underline underline-offset-2 hover:text-white">
              Inspect Ledger at /record
            </Link>
          </p>
          <h1 className="mt-3 font-display text-4xl uppercase tracking-tight text-white sm:text-6xl">
            Sports Market Data, Live Price-Gap Software &amp; Sniper Desk
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-base text-[#C4BFB6] sm:text-lg">
            One unified Whop checkout. Start with continuous Pro access to our live multi-sport
            PrizePicks &amp; Underdog market-gap scanner, Sniper 5 NFL card, and DraftKings DFS cores,
            or pick up an auto-rotating single-slate pass.
          </p>
          <div
            data-testid="tonight-pricing-urgent-bar"
            className="mx-auto mt-6 flex max-w-4xl flex-wrap items-center justify-center gap-3 border border-[#FF4D2E]/50 bg-[#0E1015] p-4"
          >
            <span className="font-mono text-[11px] font-bold uppercase tracking-[0.16em] text-[#FF4D2E]">
              Thanksgiving Tripleheader Today (CHI @ DET, PHI @ DAL, KC @ BUF) · 72h Credit Toward Pro
            </span>
            <div className="flex flex-wrap justify-center gap-2.5">
              <a
                href="/api/packages/checkout?packageSlug=thanksgiving-5game-pack"
                className="inline-flex min-h-[44px] items-center justify-center rounded bg-[#FF4D2E] px-4 text-xs font-bold uppercase tracking-wider text-white hover:bg-[#e03e20]"
              >
                Thanksgiving Slate · $14
              </a>
              <a
                href="/api/packages/checkout?packageSlug=primetime-showdown-pack"
                className="inline-flex min-h-[44px] items-center justify-center rounded border border-[#FF4D2E]/70 px-4 text-xs font-bold uppercase tracking-wider text-white hover:bg-[#FF4D2E]/15"
              >
                Primetime Showdown · $9
              </a>
              <a
                href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                className="inline-flex min-h-[44px] items-center justify-center rounded border border-[#EDE8E0]/40 px-4 text-xs font-bold uppercase tracking-wider text-[#EDE8E0] hover:border-[#FF4D2E]"
              >
                Pro Founding · $39/mo
              </a>
              <a
                href="https://whop.com/checkout/plan_vrJX4trKVp9Qs"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-[44px] items-center justify-center rounded border border-[#252833] px-4 text-xs font-semibold uppercase tracking-wider text-[#C4BFB6] hover:border-[#FF4D2E] hover:text-white"
              >
                $0 Free Proof Room
              </a>
            </div>
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/ev"
              className="inline-flex min-h-[46px] items-center justify-center rounded bg-[#FF4D2E] px-6 text-xs font-bold uppercase tracking-wider text-white transition-colors hover:bg-[#e03e20]"
            >
              Open Live Edge Scanner →
            </Link>
            <Link
              href="/packages"
              className="inline-flex min-h-[46px] items-center justify-center rounded border border-[#EDE8E0]/40 px-6 text-xs font-bold uppercase tracking-wider text-[#EDE8E0] transition-colors hover:border-[#FF4D2E] hover:text-[#FF4D2E]"
            >
              View Stage-5 Gate Status →
            </Link>
            <Link
              href="/fantasy/dfs"
              className="inline-flex min-h-[46px] items-center justify-center rounded border border-[#EDE8E0]/40 px-6 text-xs font-bold uppercase tracking-wider text-[#EDE8E0] transition-colors hover:border-[#FF4D2E] hover:text-[#FF4D2E]"
            >
              Open DraftKings DFS Suite →
            </Link>
          </div>
        </header>

        {/* Door 1: Continuous GSE Pro / Elite Whop Membership */}
        <section id="season-membership" className="mt-12" aria-labelledby="pricing-pro-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#FF4D2E]">
                Door 1 · Continuous Software &amp; Analytics Access
              </p>
              <h2 id="pricing-pro-heading" className="mt-2 font-display text-3xl uppercase text-white">
                GSE Pro &amp; Elite Membership
              </h2>
            </div>
            <span className="border border-[#FF4D2E] px-3 py-1 font-mono text-[11px] uppercase tracking-[0.18em] text-[#FF4D2E]">
              {FOUNDING_SEAT_COPY}
            </span>
          </div>

          <div className="mt-6 border border-[#252833] bg-[#0E1015] p-6 sm:p-8">
            <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
              <div>
                <p className="text-sm leading-6 text-[#C4BFB6]">
                  Full access to our daily Multi-Sport Pick&apos;em &amp; Consensus Price Scanner
                  (PrizePicks &amp; Underdog vs two-sided sharp books across NFL, NBA, NHL, and CFB),
                  the ultra-selective Sniper 5 NFL desk (3-8 official plays/week max), DraftKings
                  Classic &amp; Showdown cores, and free pass reasoning.
                </p>
                <ul className="mt-4 grid gap-2 text-xs text-[#EDE8E0] sm:grid-cols-2">
                  <li>✓ Live PrizePicks &amp; Underdog Price-Gap Board (/ev)</li>
                  <li>✓ Sniper 5 NFL Official Releases (XX/100 scale)</li>
                  <li>✓ DraftKings Cash &amp; GPP Lineup Cores</li>
                  <li>✓ 30-Day Closing-Line Audit Pledge (/packages)</li>
                </ul>
              </div>
              <div className="border-t border-[#252833] pt-4 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-0">
                <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#8F8A82]">
                  Founding monthly rate
                </p>
                <p className="mt-1 font-display text-4xl text-white">
                  ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(0)}
                  <span className="text-base font-normal text-[#8F8A82]">/mo</span>
                </p>
                <p className="mt-2 text-xs text-[#8F8A82]">
                  Or ${(MEMBERSHIP_PRICING.standardMonthlyCents / 100).toFixed(0)}/mo Elite · $
                  {(MEMBERSHIP_PRICING.restOfSeasonCents / 100).toFixed(0)} Rest-of-Season + Playoffs
                </p>
              </div>
            </div>
            <div className="mt-6 border-t border-[#252833] pt-6">
              <MembershipPlans gate={gate} availability={membershipAvailability} />
            </div>
          </div>
        </section>

        {/* Door 2: Single-Slate Auto-Rotating Packs */}
        <section id="single-slate-packs" className="mt-14" aria-labelledby="pricing-slate-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#8F8A82]">
                Door 2 · Stage-5 Gated Single-Slate Passes ({activeSlate.slateLabel})
              </p>
              <h2 id="pricing-slate-heading" className="mt-2 font-display text-3xl uppercase text-white">
                Single-Slate NFL Packs
              </h2>
            </div>
            <span className="font-mono text-xs text-[#C4BFB6]">
              Gate: {gate.checkoutEnabled ? `OPEN (${gate.officialPlayCount} plays)` : "PASS MODE"}
            </span>
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            {TWO_DOOR_PACK_OFFERS.map((offer) => {
              const avail = slateAvailability.find((a) => a.offerSlug === offer.slug);
              return (
                <SingleSlateCard
                  key={offer.slug}
                  offer={offer}
                  gate={gate}
                  standardConfigured={avail?.standardConfigured ?? false}
                  creditBackConfigured={avail?.creditBackConfigured ?? false}
                />
              );
            })}
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
