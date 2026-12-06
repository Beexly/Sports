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
      <main id="main-content" className="mx-auto w-full max-w-6xl px-4 pb-20 pt-10 sm:px-6 sm:pt-14 lg:px-8">
        <header className="scroll-mt-32 border-b border-mineral pb-10">
          <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-ion-1">
            <div className="inline-flex flex-wrap items-center gap-x-2.5 gap-y-0.5 font-mono text-[13px] font-medium uppercase tracking-[0.12em] text-ion-2">
              <span>
                <span className="mr-2 inline-block h-2 w-2 rounded-full bg-signal align-middle" aria-hidden="true" />
                {activeSlate.slateLabel} · Official Ledger {formatWlp(verifiedLedger.official.wlp)} (
                {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u)
              </span>
              <span className="hidden sm:inline" aria-hidden="true">
                ·
              </span>
              <Link
                href="/record"
                className="inline-flex min-h-[44px] items-center font-numerals text-[13px] font-semibold uppercase tracking-[0.1em] text-signal-soft underline underline-offset-4 transition-[color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:text-ion-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal focus-visible:ring-offset-2 focus-visible:ring-offset-obsidian"
              >
                Inspect Ledger at /record
              </Link>
            </div>
            <span className="rounded-md border border-caution/50 bg-caution/10 px-3 py-1.5 font-mono text-[13px] font-semibold text-caution">
              Code {ACTIVE_PRE_KICKOFF_PROMO_CODE}: 20% off first payment
            </span>
          </div>

          <h1 className="mt-4 max-w-4xl text-balance font-display text-4xl uppercase leading-[1.02] tracking-[-0.02em] text-ion-white sm:text-5xl lg:text-6xl">
            Sports Market Data, Live Price-Gap Software &amp; Galaxy Picks
          </h1>

          <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
            <p className="max-w-2xl text-pretty text-base leading-relaxed text-ion-1 sm:text-[17px] sm:leading-[26px]">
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
              className="inline-flex min-h-[48px] w-full shrink-0 items-center justify-center rounded-md border border-mineral-hi bg-eclipse px-5 py-3 text-center font-numerals text-sm font-bold uppercase tracking-[0.1em] text-ion-white transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-plasma hover:bg-titanium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-plasma focus-visible:ring-offset-2 focus-visible:ring-offset-obsidian sm:w-auto"
            >
              Start Free - Free Whop War Room ($0)
            </TrackedCheckoutLink>
          </div>
        </header>

        {/* Door 1: Continuous GSE Pro / Elite Whop Membership (first focus right above the fold) */}
        <section id="season-membership" className="mt-14 scroll-mt-32" aria-labelledby="pricing-pro-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-3">
            <div>
              <h2
                id="pricing-pro-heading"
                className="text-balance font-display text-3xl uppercase leading-[1.05] tracking-[-0.02em] text-ion-white sm:text-4xl"
              >
                GSE Pro &amp; Elite Membership
              </h2>
              <p className="mt-2 max-w-2xl text-pretty text-[15px] leading-6 text-ion-1">
                Founding monthly rate starts at ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(0)}/mo
                {" "}- full daily access to Live Price Gaps (/ev), Galaxy Picks (XX/100 scale),
                DraftKings DFS lineups, and our 30-Day Closing-Line Audit Pledge.
              </p>
            </div>
            <span className="shrink-0 rounded-md border border-mineral-hi bg-titanium px-3.5 py-2 font-mono text-[13px] font-semibold uppercase tracking-[0.12em] text-ion-white">
              {FOUNDING_SEAT_COPY}
            </span>
          </div>

          <div className="mt-6 rounded-[14px] border border-mineral bg-eclipse p-5 sm:p-7">
            <MembershipPlans gate={gate} availability={membershipAvailability} />
          </div>
        </section>

        {/* Door 2: Single-Slate Auto-Rotating Packs */}
        <section
          id="single-slate-packs"
          className="mt-16 scroll-mt-32"
          aria-labelledby="pricing-slate-heading"
          data-stage-policy="One-Time Stage-5 Gated Single-Slate Passes"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-3">
            <div>
              <h2
                id="pricing-slate-heading"
                className="text-balance font-display text-3xl uppercase leading-[1.05] tracking-[-0.02em] text-ion-white sm:text-4xl"
              >
                Single-Slate NFL Packs
              </h2>
              <p className="mt-2 max-w-2xl text-pretty text-[15px] leading-6 text-ion-1">
                One-time weekend passes ({activeSlate.slateLabel}), including the{" "}
                <strong className="text-ion-white">$39 Credit-Back Sunday Slate</strong> (with 7-day
                free same-tier replacement if it finishes even or down).
              </p>
            </div>
            <span
              className={`inline-flex shrink-0 items-center gap-2 rounded-md border bg-eclipse px-3.5 py-2 font-mono text-[13px] font-semibold uppercase tracking-[0.12em] ${
                gate.checkoutEnabled
                  ? "border-signal/40 text-signal-soft"
                  : "border-caution/40 text-caution"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${gate.checkoutEnabled ? "bg-signal" : "bg-caution"}`}
                aria-hidden="true"
              />
              {gate.checkoutEnabled
                ? `Checkout open (${gate.officialPlayCount} plays cleared)`
                : "Paused until plays clear"}
            </span>
          </div>

          <div className="mt-7 grid gap-6 sm:grid-cols-2">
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
        <section className="mt-16 rounded-[14px] border border-mineral bg-eclipse p-6 sm:p-7">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
            <p className="max-w-sm text-pretty text-[15px] leading-6 text-ion-1">
              Explore our free tools or check every settled bet before choosing a plan:
            </p>
            <div className="flex flex-wrap items-center gap-2.5 lg:shrink-0">
              <Link
                href="/ev"
                className="inline-flex min-h-[44px] w-full items-center justify-center whitespace-nowrap rounded-md border border-mineral-hi bg-obsidian px-4 py-2.5 text-center font-numerals text-[13px] font-bold uppercase tracking-[0.1em] text-ion-white transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-signal hover:bg-titanium hover:text-signal-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse sm:w-auto"
              >
                Open Live Edge Scanner
              </Link>
              <Link
                href="/fantasy/dfs"
                className="inline-flex min-h-[44px] w-full items-center justify-center whitespace-nowrap rounded-md border border-mineral-hi bg-obsidian px-4 py-2.5 text-center font-numerals text-[13px] font-bold uppercase tracking-[0.1em] text-ion-white transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-signal hover:bg-titanium hover:text-signal-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse sm:w-auto"
              >
                Open DraftKings DFS Suite
              </Link>
              <Link
                href="/packages"
                className="inline-flex min-h-[44px] w-full items-center justify-center whitespace-nowrap rounded-md border border-mineral-hi bg-obsidian px-4 py-2.5 text-center font-numerals text-[13px] font-bold uppercase tracking-[0.1em] text-ion-white transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-signal hover:bg-titanium hover:text-signal-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse sm:w-auto"
              >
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
