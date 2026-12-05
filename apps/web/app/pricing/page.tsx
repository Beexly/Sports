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
import {
  ACTIVE_PRE_KICKOFF_PROMO_CODE,
  FREE_WAR_ROOM_WHOP_URL,
} from "@/lib/conversion/week12-primetime-config";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { verifiedLedger, formatWlp } from "@/lib/ledger/verified-ledger-view";
import { PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS } from "@/lib/ledger/public-record";
import { SingleSlateCard, MembershipPlans } from "@/app/packages/_components/two-door-checkout";
import { isTerminalV2PricingEnabled } from "@/lib/pricing/terminal-v2-tiers";
import { TerminalV2PricingView } from "@/components/pricing/terminal-v2-pricing-view";
import { TonightPrimetimeFastDoors } from "@/components/conversion/TonightPrimetimeFastDoors";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Pricing & Plans | Galaxy Sports Edge" },
  description:
    "Simple Galaxy Sports Edge Whop checkout: $39 Credit-Back Sunday Slate (free same-tier replacement pack for 7 days if it finishes even or down, use it or lose it; does not apply toward $149 Rest-of-Season), Pro Founding ($39/mo), or Free Whop War Room.",
  alternates: { canonical: "/pricing" },
  openGraph: {
    title: "GSE Plans: $39 Credit-Back Sunday Slate & $149 Rest-of-Season | Galaxy Sports Edge",
    description:
      "Use code SHARP20 for 20% off your first payment (new users, all products - the $29 Standard pack drops to $23.20), get 7-day same-tier Credit-Back protection on $39 Sunday packs (use it or lose it; not applied toward $149 Rest-of-Season), or join the Free Whop War Room.",
    url: "https://www.galaxysportsedge.com/pricing",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=pricing",
        width: 1200,
        height: 630,
        alt: "GSE Plans & $39 Credit-Back Sunday Slate",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "GSE Plans: $39 Credit-Back Sunday Slate & $149 Rest-of-Season",
    description:
      "1-click Whop checkout with code SHARP20 (20% off your first payment, new users, all products), 7-day same-tier Credit-Back protection, $149 Rest-of-Season Pass, and public graded ledger at /record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=pricing"],
  },
};

export default async function PricingPage(): Promise<JSX.Element> {
  const gate = await getStage5GateStatus();

  if (isTerminalV2PricingEnabled()) {
    return (
      <div className="relative min-h-screen w-full bg-carbon text-ion-white">
        <Nav />
        <main id="main-content">
          <div className="mx-auto max-w-6xl px-4 pb-16 pt-10 sm:px-6 sm:pt-14 lg:px-8">
            <TonightPrimetimeFastDoors surface="pricing" checkoutEnabled={gate.checkoutEnabled} />
          </div>
          <TerminalV2PricingView />
        </main>
        <Footer />
      </div>
    );
  }

  const activeSlate = getActiveSlateMeta();
  const slateAvailability = singleSlateCheckoutAvailability();
  const membershipAvailability = membershipCheckoutAvailability();

  return (
    <div className="relative min-h-screen w-full bg-carbon text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-4 pb-16 pt-8 sm:px-6 sm:pt-10 lg:px-8">
        <header className="border-b border-mineral pb-8">
          <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-ion-1">
            <p className="font-mono text-xs uppercase tracking-[0.14em] text-ion-2">
              {activeSlate.slateLabel} · Official Ledger {formatWlp(verifiedLedger.official.wlp)} (
              {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u) ·{" "}
              <Link href="/record" className="text-signal underline underline-offset-4 hover:text-ion-white">
                Inspect Ledger at /record
              </Link>
            </p>
            <span className="rounded border border-caution/50 bg-caution/10 px-2.5 py-1 font-mono text-xs font-semibold text-caution">
              Code {ACTIVE_PRE_KICKOFF_PROMO_CODE}: 20% off first payment
            </span>
          </div>

          <h1 className="mt-4 font-display text-4xl uppercase tracking-tight text-ion-white sm:text-5xl">
            Sports Market Data, Live Price-Gap Software &amp; Galaxy Picks
          </h1>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
            <p className="max-w-2xl text-base leading-relaxed text-ion-1">
              Pick a monthly plan for daily tools, grab a one-time weekend pack below, or start free
              first. Code <strong className="text-ion-white">{ACTIVE_PRE_KICKOFF_PROMO_CODE}</strong>{" "}
              takes 20% off your first payment for new users.
            </p>
            <TrackedCheckoutLink
              href={FREE_WAR_ROOM_WHOP_URL}
              target="_blank"
              rel="noopener noreferrer"
              data-testid="pricing-free-war-room-cta"
              eventName="free_war_room_clicked"
              surface="pricing_header"
              packageSlug="free-war-room"
              plan="free"
              ctaLabel="free_whop_war_room"
              className="inline-flex min-h-[48px] items-center justify-center rounded-md border border-ion-2/70 bg-eclipse px-5 text-sm font-semibold text-ion-white transition-colors hover:border-plasma hover:text-caution"
            >
              Start Free - Free Whop War Room ($0)
            </TrackedCheckoutLink>
          </div>
        </header>

        {/* Door 1: Continuous GSE Pro / Elite Whop Membership (first focus right above the fold) */}
        <section id="season-membership" className="mt-8 scroll-mt-24" aria-labelledby="pricing-pro-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <div>
              <h2 id="pricing-pro-heading" className="font-display text-3xl uppercase text-ion-white">
                GSE Pro &amp; Elite Membership
              </h2>
              <p className="mt-1 text-sm text-ion-1">
                Founding monthly rate starts at ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(0)}/mo
                {" "}- full daily access to Live Price Gaps (/ev), Galaxy Picks (XX/100 scale),
                DraftKings DFS lineups, and our 30-Day Closing-Line Audit Pledge.
              </p>
            </div>
            <span className="rounded border border-caution/50 bg-caution/10 px-3 py-1 font-mono text-xs font-semibold text-caution">
              {FOUNDING_SEAT_COPY}
            </span>
          </div>

          <div className="mt-5 rounded-xl border border-mineral bg-eclipse p-5 sm:p-6">
            <MembershipPlans gate={gate} availability={membershipAvailability} />
          </div>
        </section>

        {/* Door 2: Single-Slate Auto-Rotating Packs */}
        <section
          id="single-slate-packs"
          className="mt-12 scroll-mt-24"
          aria-labelledby="pricing-slate-heading"
          data-stage-policy="One-Time Stage-5 Gated Single-Slate Passes"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <div>
              <h2 id="pricing-slate-heading" className="font-display text-3xl uppercase text-ion-white">
                Single-Slate NFL Packs
              </h2>
              <p className="mt-1 text-sm text-ion-1">
                One-time weekend passes ({activeSlate.slateLabel}), including the{" "}
                <strong className="text-ion-white">$39 Credit-Back Sunday Slate</strong> (with 7-day
                free same-tier replacement if it finishes even or down).
              </p>
            </div>
            <span className="font-mono text-xs font-semibold text-ion-2">
              {gate.checkoutEnabled
                ? `Checkout open (${gate.officialPlayCount} plays cleared)`
                : "Paused until plays clear"}
            </span>
          </div>

          <div className="mt-6 grid gap-6 sm:grid-cols-2">
            {TWO_DOOR_PACK_OFFERS.filter((offer) => offer.forSale !== false).map((offer) => {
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

        {/* Calm utility links footer */}
        <section className="mt-12 border-t border-mineral pt-6">
          <div className="flex flex-wrap items-center justify-between gap-4 text-sm text-ion-1">
            <p className="text-xs text-ion-2">
              Explore our free tools or check every settled bet before choosing a plan:
            </p>
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 font-mono text-xs uppercase tracking-wider">
              <Link href="/ev" className="inline-flex min-h-[44px] items-center text-ion-white underline underline-offset-4 hover:text-plasma">
                Open Live Edge Scanner
              </Link>
              <Link href="/fantasy/dfs" className="inline-flex min-h-[44px] items-center text-ion-white underline underline-offset-4 hover:text-plasma">
                Open DraftKings DFS Suite
              </Link>
              <Link href="/packages" className="inline-flex min-h-[44px] items-center text-ion-white underline underline-offset-4 hover:text-plasma">
                View Stage-5 Gate Status
              </Link>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
