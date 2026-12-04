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
import { getActiveSlateMeta, isPackWindowOpen } from "@/lib/packages/current-slate-meta";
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
    "Unified Galaxy Sports Edge Whop checkout: $39 Credit-Back Sunday Slate (full $39 upgrade credit toward $149 Rest-of-Season Pass), Pro Founding ($39/mo, code SHARP20 on eligible standard/membership plans), or Free Whop War Room.",
  alternates: { canonical: "/pricing" },
  openGraph: {
    title: "GSE Plans: $39 Credit-Back Sunday Slate & $149 Rest-of-Season | Galaxy Sports Edge",
    description:
      "Use code SHARP20 for 20% off eligible Standard & Membership plans (Credit-Back SKUs excluded), apply full $39 Sunday Credit-Back toward $149 Rest-of-Season + Playoffs, or start free in the Whop War Room.",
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
      "1-click Whop access with code SHARP20 on Standard & Memberships, clear $149 Rest-of-Season upgrade, and public graded ledger at /record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=pricing"],
  },
};

export default async function PricingPage(): Promise<JSX.Element> {
  if (isTerminalV2PricingEnabled()) {
    return (
      <div className="relative min-h-screen w-full bg-carbon text-ion-white">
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
  const blackFridayOffer = TWO_DOOR_PACK_OFFERS.find((o) => o.slug === "thanksgiving-5game-pack");
  const blackFridayOpen = isPackWindowOpen("THANKSGIVING_SLATE") && blackFridayOffer?.forSale !== false;
  const gate = await getStage5GateStatus();
  const slateAvailability = singleSlateCheckoutAvailability();
  const membershipAvailability = membershipCheckoutAvailability();

  return (
    <div className="relative min-h-screen w-full bg-carbon text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
        <header className="border-b border-mineral pb-10 text-center">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-plasma">
            {activeSlate.slateLabel} Active | Official Ledger {formatWlp(verifiedLedger.official.wlp)} |{" "}
            {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u ({formatUnits(verifiedLedger.official.units.total)} weighted) |{" "}
            <Link href="/record" className="underline underline-offset-2 hover:text-ion-white">
              Inspect Ledger at /record
            </Link>
          </p>
          <h1 className="mt-3 font-display text-4xl uppercase tracking-tight text-ion-white sm:text-6xl">
            Sports Market Data, Live Price-Gap Software &amp; Sniper Desk
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-base text-ion-1 sm:text-lg">
            Start with <strong className="text-ion-white">$39/mo Pro Founding</strong>, compare{" "}
            <strong className="text-ion-white">$79/mo Elite</strong>, or unlock the{" "}
            <strong className="text-plasma">$149 Rest-of-Season Pass</strong> + Playoffs (apply full
            $39 Credit-Back Sunday Slate upgrade credit or use code{" "}
            <strong className="text-plasma">{ACTIVE_PRE_KICKOFF_PROMO_CODE}</strong> on Standard &amp; Memberships).
          </p>
          <div
            data-testid="tonight-pricing-urgent-bar"
            className="mx-auto mt-6 flex max-w-5xl flex-col gap-4 border border-mineral-hi bg-eclipse p-5"
          >
            <div className="flex flex-wrap items-center justify-center gap-2.5">
              <span className="font-mono text-[11px] font-bold uppercase tracking-[0.16em] text-plasma">
                {blackFridayOpen
                  ? "Featured Revenue Path | Black Friday DEN @ PIT ($14) & $39 Credit-Back Sunday -> $149 Rest-of-Season"
                  : gate.checkoutEnabled
                    ? "Featured Revenue Path | $39 Credit-Back Sunday Slate -> $149 Rest-of-Season + Playoffs"
                    : "Continuous Live Access | $39/mo Pro Founding & $79/mo Elite -> $149 Rest-of-Season + Playoffs"}
              </span>
              <span
                data-testid="pricing-sharp20-badge"
                className="border border-plasma/60 bg-plasma/10 px-2.5 py-0.5 font-mono text-[11px] font-bold uppercase tracking-[0.16em] text-plasma"
              >
                Code {ACTIVE_PRE_KICKOFF_PROMO_CODE} | Save $6+ on Standard &amp; Memberships (Credit-Back Excluded)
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
                  className="inline-flex min-h-[46px] items-center justify-center rounded bg-plasma px-6 text-xs font-bold uppercase tracking-wider text-plasma-ink transition hover:bg-plasma-glow"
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
                  className="inline-flex min-h-[46px] items-center justify-center rounded bg-plasma px-6 text-xs font-bold uppercase tracking-wider text-plasma-ink transition hover:bg-plasma-glow"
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
                className="inline-flex min-h-[46px] items-center justify-center rounded border border-mineral-hi bg-carbon px-6 text-xs font-semibold uppercase tracking-wider text-ion-white transition hover:border-plasma"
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
                className="font-semibold text-plasma hover:text-ion-white"
              >
                $149 Rest-of-Season + Playoffs -&gt;
              </TrackedCheckoutLink>
              {!gate.checkoutEnabled ? (
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
                  data-whop-plan="plan_sJD1XkNEFaPS4"
                  data-whop-url={SUNDAY_CREDIT_BACK_WHOP_URL}
                  surface="pricing_urgent_bar"
                  packageSlug="sunday-full-slate-pack"
                  plan="credit-back"
                  ctaLabel="sunday_credit_back_39"
                  className="text-ion-1 underline underline-offset-4 hover:text-ion-white"
                >
                  Sunday Credit-Back ($39 - Opens at Gate Clear)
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
        <section id="season-membership" className="mt-12" aria-labelledby="pricing-pro-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-plasma">
                Door 1 | Continuous Software &amp; Analytics Access
              </p>
              <h2 id="pricing-pro-heading" className="mt-2 font-display text-3xl uppercase text-ion-white">
                GSE Pro &amp; Elite Membership
              </h2>
            </div>
            <span className="border border-plasma px-3 py-1 font-mono text-[11px] uppercase tracking-[0.18em] text-plasma">
              {FOUNDING_SEAT_COPY}
            </span>
          </div>

          <div className="mt-6 border border-mineral bg-eclipse p-6 sm:p-8">
            <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
              <div>
                <p className="text-sm leading-6 text-ion-1">
                  Full access to our daily Multi-Sport Pick&apos;em &amp; Consensus Price Scanner
                  (PrizePicks &amp; Underdog vs two-sided sharp books across NFL, NBA, NHL, and CFB),
                  the ultra-selective Sniper 5 NFL desk (3-8 official plays per slate week max), DraftKings
                  Classic &amp; Showdown cores, and free pass reasoning.
                </p>
                <ul className="mt-4 grid gap-2 text-xs text-ion-white sm:grid-cols-2">
                  <li>[+] Live PrizePicks &amp; Underdog Price-Gap Board (/ev)</li>
                  <li>[+] Sniper 5 NFL Official Releases (XX/100 scale)</li>
                  <li>[+] DraftKings Cash &amp; GPP Lineup Cores</li>
                  <li>[+] 30-Day Closing-Line Audit Pledge (/packages)</li>
                </ul>
              </div>
              <div className="border-t border-mineral pt-4 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-0">
                <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-ion-2">
                  Founding monthly rate | Pro $39/mo | Elite $79/mo | $149 Rest-of-Season
                </p>
                <p className="mt-1 font-display text-4xl text-ion-white">
                  ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(0)}
                  <span className="text-base font-normal text-ion-2">/mo Pro Founding</span>
                </p>
                <p className="mt-2 text-xs text-ion-1">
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
        <section id="single-slate-packs" className="mt-14" aria-labelledby="pricing-slate-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-ion-2">
                Door 2 | One-Time Stage-5 Gated Single-Slate Passes ({activeSlate.slateLabel})
              </p>
              <h2 id="pricing-slate-heading" className="mt-2 font-display text-3xl uppercase text-ion-white">
                Single-Slate NFL Packs
              </h2>
            </div>
            <span className="font-mono text-xs text-ion-1">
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
