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
  REST_OF_SEASON_WHOP_URL,
  SUNDAY_CREDIT_BACK_WHOP_URL,
} from "@/lib/conversion/week12-primetime-config";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { verifiedLedger, formatWlp, formatUnits } from "@/lib/ledger/verified-ledger-view";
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
      <main id="main-content" className="mx-auto max-w-6xl px-4 pb-16 pt-10 sm:px-6 sm:pt-14 lg:px-8">
        <header className="scroll-mt-32 border-b border-mineral pb-10 text-center">
          <p className="inline-flex flex-wrap items-center justify-center gap-2 rounded-full border border-signal/35 bg-signal/10 px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-signal-soft sm:text-sm">
            {activeSlate.slateLabel} Active | Official Ledger {formatWlp(verifiedLedger.official.wlp)} |{" "}
            {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u ({formatUnits(verifiedLedger.official.units.total)} weighted) |{" "}
            <Link href="/record" className="text-signal underline underline-offset-2 hover:text-ion-white">
              Inspect Ledger at /record
            </Link>
          </p>
          <h1 className="mt-3 font-display text-4xl uppercase tracking-tight text-ion-white sm:text-6xl">
            Sports Market Data, Live Price-Gap Software &amp; Galaxy Picks
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-ion-white/90 sm:text-lg">
            Choose what fits you best: <strong className="text-ion-white">$39/mo Pro Founding</strong>,{" "}
            <strong className="text-ion-white">$79/mo Elite</strong>, or the{" "}
            <strong className="font-bold text-caution">$149 Rest-of-Season Pass</strong> + Playoffs. Prefer one
            weekend? Grab the <strong className="text-ion-white">$39 Credit-Back Sunday Slate</strong>: if
            it finishes even or down, you get a free same-tier replacement pack for 7 days (use it or
            lose it; does not apply toward $149 Rest-of-Season). Use code{" "}
            <strong className="rounded border border-caution/50 bg-caution/15 px-1.5 py-0.5 font-mono text-sm font-bold text-caution">
              {ACTIVE_PRE_KICKOFF_PROMO_CODE}
            </strong>{" "}
            for 20% off your first payment (new users, all products - $29 Standard drops to $23.20).
          </p>
          <div
            aria-label="Not Sure Which One To Pick"
            className="mx-auto mt-6 grid max-w-5xl gap-3 text-left sm:grid-cols-3"
          >
            <div className="rounded-lg border border-mineral-hi border-l-2 border-l-plasma bg-eclipse p-5">
              <p className="flex items-center gap-2 text-sm font-bold uppercase tracking-[0.1em] text-ion-white">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded border border-caution/50 bg-caution/15 font-mono text-xs font-bold text-caution">
                  1
                </span>
                Start Free
              </p>
              <p className="mt-2 text-[15px] leading-6 text-ion-white/90">
                Join the Free Whop War Room ($0) or open /ev to browse live price gaps first.
              </p>
            </div>
            <div className="rounded-lg border border-mineral-hi border-l-2 border-l-plasma bg-eclipse p-5">
              <p className="flex items-center gap-2 text-sm font-bold uppercase tracking-[0.1em] text-ion-white">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded border border-caution/50 bg-caution/15 font-mono text-xs font-bold text-caution">
                  2
                </span>
                Try Weekend
              </p>
              <p className="mt-2 text-[15px] leading-6 text-ion-white/90">
                $29 Standard or $39 Credit-Back (free same-tier replacement for 7 days if it misses).
              </p>
            </div>
            <div className="rounded-lg border border-mineral-hi border-l-2 border-l-plasma bg-eclipse p-5">
              <p className="flex items-center gap-2 text-sm font-bold uppercase tracking-[0.1em] text-ion-white">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded border border-caution/50 bg-caution/15 font-mono text-xs font-bold text-caution">
                  3
                </span>
                Go Pro
              </p>
              <p className="mt-2 text-[15px] leading-6 text-ion-white/90">
                $39/mo Pro Founding or $149 Rest-of-Season Pass covering every sport daily.
              </p>
            </div>
          </div>
          <div
            data-testid="tonight-pricing-urgent-bar"
            className="mx-auto mt-6 flex max-w-5xl flex-col gap-4 rounded-lg border border-mineral-hi bg-eclipse p-6"
          >
            <div className="flex flex-wrap items-center justify-center gap-2.5">
              <span className="text-sm font-bold tracking-wide text-ion-white sm:text-base">
                {gate.checkoutEnabled
                  ? "$39 Credit-Back Sunday Slate - 7-Day Free Same-Tier Replacement (Use It or Lose It)"
                  : "Live Now: $39/mo Pro Founding & $149 Rest-of-Season Pass + Playoffs"}
              </span>
              <span
                data-testid="pricing-sharp20-badge"
                className="rounded border border-caution/60 bg-caution/15 px-3.5 py-1.5 font-mono text-xs font-bold uppercase tracking-wide text-caution sm:text-sm"
              >
                Code {ACTIVE_PRE_KICKOFF_PROMO_CODE} - 20% Off $29 = $5.80 Off -&gt; $23.20 (First Payment, New Users, All Products)
              </span>
            </div>
            <div className="flex flex-wrap justify-center gap-3">
              {gate.checkoutEnabled ? (
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
                  data-whop-plan="plan_sJD1XkNEFaPS4"
                  data-whop-url={SUNDAY_CREDIT_BACK_WHOP_URL}
                  surface="pricing_urgent_bar"
                  packageSlug="sunday-full-slate-pack"
                  plan="credit-back"
                  ctaLabel="sunday_credit_back_39"
                  className="inline-flex min-h-[46px] items-center justify-center rounded bg-plasma px-6 text-sm font-extrabold uppercase tracking-wider text-carbon transition hover:bg-plasma-glow"
                >
                  $39 Credit-Back Sunday Slate -&gt;
                </TrackedCheckoutLink>
              ) : (
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                  surface="pricing_urgent_bar"
                  packageSlug="season-membership"
                  plan="founding-monthly"
                  ctaLabel="pro_founding_39_mo"
                  className="inline-flex min-h-[46px] items-center justify-center rounded bg-plasma px-6 text-sm font-extrabold uppercase tracking-wider text-carbon transition hover:bg-plasma-glow"
                >
                  Start GSE Pro Founding | $39/mo -&gt;
                </TrackedCheckoutLink>
              )}
              <TrackedCheckoutLink
                href={FREE_WAR_ROOM_WHOP_URL}
                target="_blank"
                rel="noopener noreferrer"
                data-testid="pricing-free-war-room-cta"
                eventName="free_war_room_clicked"
                surface="pricing_urgent_bar"
                packageSlug="free-war-room"
                plan="free"
                ctaLabel="free_whop_war_room"
                className="inline-flex min-h-[46px] items-center justify-center rounded border border-ion-2/70 bg-carbon px-6 text-sm font-bold uppercase tracking-wider text-ion-white transition hover:border-plasma"
              >
                $0 Free Whop War Room -&gt;
              </TrackedCheckoutLink>
            </div>
            <div className="flex flex-wrap items-center justify-center gap-x-5 gap-y-2 border-t border-mineral pt-3 font-mono text-xs uppercase tracking-[0.12em]">
              <TrackedCheckoutLink
                href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
                data-whop-plan="plan_uQBNjfb1VOsWu"
                data-whop-url={REST_OF_SEASON_WHOP_URL}
                surface="pricing_urgent_bar"
                packageSlug="season-membership"
                plan="rest-of-season"
                ctaLabel="rest_of_season_149"
                className="font-bold text-caution underline decoration-caution/60 underline-offset-4 hover:text-ion-white"
              >
                $149 Rest-of-Season + Playoffs -&gt;
              </TrackedCheckoutLink>
              {!gate.checkoutEnabled ? (
                <TrackedCheckoutLink
                  href={FREE_WAR_ROOM_WHOP_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  eventName="free_war_room_clicked"
                  surface="pricing_urgent_bar"
                  packageSlug="free-war-room"
                  plan="free"
                  ctaLabel="start_free_war_room"
                  className="text-ion-1 underline underline-offset-4 hover:text-ion-white"
                >
                  Start Free - $0 Whop War Room
                </TrackedCheckoutLink>
              ) : null}
              <Link href="/ev" className="text-ion-1 underline underline-offset-4 hover:text-ion-white">
                Open Free /ev Scanner
              </Link>
              <Link href="/packages" className="text-ion-1 underline underline-offset-4 hover:text-ion-white">
                Compare All Slate Packs
              </Link>
            </div>
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/ev"
              className="inline-flex min-h-[46px] items-center justify-center rounded border border-mineral-hi bg-eclipse px-6 text-xs font-bold uppercase tracking-wider text-ion-white transition-colors hover:border-plasma hover:text-plasma"
            >
              Open Live Edge Scanner -&gt;
            </Link>
            <Link
              href="/packages"
              className="inline-flex min-h-[46px] items-center justify-center rounded border border-mineral px-6 text-xs font-bold uppercase tracking-wider text-ion-1 transition-colors hover:border-plasma hover:text-ion-white"
            >
              View Stage-5 Gate Status -&gt;
            </Link>
            <Link
              href="/fantasy/dfs"
              className="inline-flex min-h-[46px] items-center justify-center rounded border border-mineral px-6 text-xs font-bold uppercase tracking-wider text-ion-1 transition-colors hover:border-plasma hover:text-ion-white"
            >
              Open DraftKings DFS Suite -&gt;
            </Link>
          </div>
        </header>

        {/* Door 1: Continuous GSE Pro / Elite Whop Membership */}
        <section id="season-membership" className="mt-12 scroll-mt-32" aria-labelledby="pricing-pro-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <div>
              <p className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-caution">
                Galaxy Sports Edge - Monthly &amp; Season Plans
              </p>
              <h2 id="pricing-pro-heading" className="mt-2 font-display text-3xl uppercase text-ion-white">
                GSE Pro &amp; Elite Membership
              </h2>
            </div>
            <span className="rounded border border-caution/60 bg-caution/15 px-3 py-1 font-mono text-xs font-bold uppercase tracking-[0.14em] text-caution">
              {FOUNDING_SEAT_COPY}
            </span>
          </div>

          <div className="mt-6 border border-mineral bg-eclipse p-6 sm:p-8">
            <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
              <div>
                <p className="text-[15px] leading-6 text-ion-white/90">
                  Full daily access to Live Price Gaps (PrizePicks &amp; Underdog vs sharper
                  sportsbooks across NFL, NBA, NHL, and CFB), selective Galaxy Picks, DraftKings
                  lineups, and plain-English pass notes.
                </p>
                <ul className="mt-4 grid gap-2 text-sm text-ion-white sm:grid-cols-2">
                  <li>[+] Live PrizePicks &amp; Underdog Price Gaps (/ev)</li>
                  <li>[+] Galaxy Picks Releases (XX/100 scale)</li>
                  <li>[+] DraftKings Cash &amp; Tournament Lineups</li>
                  <li>[+] 30-Day Closing-Line Audit Pledge (/packages)</li>
                </ul>
              </div>
              <div className="border-t border-mineral pt-4 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-0">
                <p className="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-ion-1">
                  Founding monthly rate | Pro $39/mo | Elite $79/mo | $149 Rest-of-Season
                </p>
                <p className="mt-1 font-display text-4xl text-ion-white">
                  ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(0)}
                  <span className="text-base font-normal text-ion-1">/mo Pro Founding</span>
                </p>
                <p className="mt-2 text-sm text-ion-1">
                  ${(MEMBERSHIP_PRICING.standardMonthlyCents / 100).toFixed(0)}/mo Elite full suite | $
                  {(MEMBERSHIP_PRICING.restOfSeasonCents / 100).toFixed(0)} one-time Rest-of-Season + Playoffs
                </p>
              </div>
            </div>
            <div className="mt-6 border-t border-mineral pt-6">
              <MembershipPlans gate={gate} availability={membershipAvailability} />
            </div>
          </div>
        </section>

        {/* Door 2: Single-Slate Auto-Rotating Packs */}
        <section id="single-slate-packs" className="mt-14 scroll-mt-32" aria-labelledby="pricing-slate-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <div>
              <p className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-caution">
                Door 2 | One-Time Stage-5 Gated Single-Slate Passes ({activeSlate.slateLabel})
              </p>
              <h2 id="pricing-slate-heading" className="mt-2 font-display text-3xl uppercase text-ion-white">
                Single-Slate NFL Packs
              </h2>
            </div>
            <span className="font-mono text-xs font-semibold text-ion-1">
              Gate: {gate.checkoutEnabled ? `OPEN (${gate.officialPlayCount} plays)` : "PASS MODE"}
            </span>
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-3">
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
      </main>
      <Footer />
    </div>
  );
}
