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
import {
  buildRouteJsonLdGraph,
  serializeJsonLdForScriptTag,
} from "@/lib/governance/gse_seo_wcag22_and_posthog_516325_pack";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
import { OfferEmailCaptureBar } from "@/components/conversion/offer-email-capture-bar";
import { PackagesHeadline } from "./_components/packages-headline";
import { SingleSlateCard, MembershipPlans } from "./_components/two-door-checkout";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Pro Membership & Auto-Rotating Slate Packs | Galaxy Sports Edge" },
  description:
    "Unified Whop checkout for Galaxy Sports Edge: $39 Credit-Back Sunday Slate, $149 Rest-of-Season Pass, continuous multi-sport +EV Scanner, and Free Whop War Room access.",
  alternates: {
    canonical: "/packages",
  },
  openGraph: {
    title: "$39 Credit-Back Sunday Slate & $149 Rest-of-Season | Galaxy Sports Edge",
    description:
      "1-click Whop checkout for $39 Credit-Back Sunday Slate, $149 Rest-of-Season Pass, code SHARP20 on Standard Packs & Memberships, and public graded ledger on /record.",
    url: "https://www.galaxysportsedge.com/packages",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=packages",
        width: 1200,
        height: 630,
        alt: "$39 Credit-Back Sunday Slate & $149 Rest-of-Season Pass",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "$39 Credit-Back Sunday Slate & $149 Rest-of-Season | Galaxy Sports Edge",
    description:
      "1-click Whop checkout, code SHARP20 on Standard & Memberships (Credit-Back excluded), and public graded ledger at /record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=packages"],
  },
};

const eyebrow = "font-numerals text-[11px] uppercase tracking-[0.22em]";

const FIVE_STAGES: readonly { readonly title: string; readonly body: string }[] = [
  {
    title: "Fresh-data check",
    body: "Injury reports, roster rulings and live market prices are verified fresh before any number is trusted.",
  },
  {
    title: "Full-market scan",
    body: "We compare soft pick'em and retail lines against sharp two-sided consensus across every tracked book.",
  },
  {
    title: "Divergence audit",
    body: "Projected edges outside the narrow verified fair-probability band trigger an automatic divergence check so hidden injuries never slip through.",
  },
  {
    title: "Uncertainty interval",
    body: "Conservative credible bounds must clear market breakeven after juice before a play qualifies.",
  },
  {
    title: "Sniper cap (3-8/wk)",
    body: "Strict maximum 3-8 official plays per week (max 1 per game). When nothing clears all five checks, checkout closes on PASS.",
  },
];

export default async function PackagesPage({
  searchParams,
}: {
  searchParams?: { checkout?: string };
} = {}): Promise<JSX.Element> {
  const gate = await getStage5GateStatus();
  const checkoutClosedBanner = searchParams?.checkout === "closed" || !gate.checkoutEnabled;
  const activeSlate = getActiveSlateMeta();
  const orderedOffers = [...TWO_DOOR_PACK_OFFERS].sort((a, b) =>
    a.slug === "sunday-full-slate-pack" ? -1 : b.slug === "sunday-full-slate-pack" ? 1 : 0,
  );
  const slateAvailability = singleSlateCheckoutAvailability();
  const membershipAvailability = membershipCheckoutAvailability();
  const packagesJsonLd = serializeJsonLdForScriptTag(buildRouteJsonLdGraph("/packages"));

  return (
    <div className="relative min-h-screen bg-gse-obsidian text-gse-white">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: packagesJsonLd }}
      />
      <Nav />
      <main id="main-content" className="mx-auto w-full max-w-6xl px-4 pb-24 pt-12 sm:px-6">
        <header className="border-b border-gse-border pb-10">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className={`${eyebrow} text-gse-cyan`}>{activeSlate.headerLabel}</p>
            <TrackedCheckoutLink
              href={FREE_WAR_ROOM_WHOP_URL}
              target="_blank"
              rel="noopener noreferrer"
              eventName="free_war_room_clicked"
              surface="packages_header"
              packageSlug="free-war-room"
              plan="free"
              ctaLabel="join_free_whop_war_room_header"
              data-testid="free-war-room-cta"
              className="inline-flex min-h-[44px] items-center gap-2 border border-gse-cyan bg-gse-cyan/10 px-4 py-2 font-numerals text-xs font-semibold uppercase tracking-[0.16em] text-gse-cyan transition-colors hover:bg-gse-cyan hover:text-gse-obsidian"
            >
              Join Free Whop War Room | $0
            </TrackedCheckoutLink>
          </div>
          <PackagesHeadline
            defaultHeadline="Two doors. One standard."
            slateLabel={activeSlate.slateLabel}
            week={activeSlate.week}
            officialPlayCount={gate.officialPlayCount}
            checkoutEnabled={gate.checkoutEnabled}
          />
          <p className="mt-5 max-w-2xl text-base leading-7 text-ion-1 sm:text-lg">
            Unlock the featured{" "}
            <strong className="text-gse-white">$39 Credit-Back Sunday Slate</strong> (full $39
            upgrade credit toward the <strong className="text-gse-white">$149 Rest-of-Season Pass</strong>),
            use code <strong className="text-gse-gold">{ACTIVE_PRE_KICKOFF_PROMO_CODE}</strong> on
            Standard Packs ($29 -&gt; $23.20) &amp; Pro/Elite Memberships, or start free inside our{" "}
            <strong className="text-gse-cyan">$0 Whop War Room</strong>.
          </p>

          <div
            data-testid="tonight-kickoff-urgent-bar"
            className="mt-7 flex flex-col gap-4 border border-gse-gold/60 bg-gse-surface p-5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2.5">
                <span className={`${eyebrow} text-gse-cyan`}>
                  {activeSlate.slateLabel} | Instant Whop Checkout
                </span>
                <span
                  data-testid="packages-sharp20-badge"
                  className={`${eyebrow} border border-gse-gold bg-gse-gold/15 px-2.5 py-1 font-semibold text-gse-gold`}
                >
                  Code {ACTIVE_PRE_KICKOFF_PROMO_CODE} | Save $6 on Standard &amp; Memberships (Credit-Back Excluded)
                </span>
              </div>
              <span className="font-numerals text-[11px] uppercase tracking-[0.14em] text-ion-1">
                Full Sunday credit applies toward $149 Rest-of-Season + Playoffs
              </span>
            </div>

            {searchParams?.checkout === "closed" || checkoutClosedBanner ? (
              <div
                role="status"
                aria-live="polite"
                data-testid="packages-checkout-closed-banner"
                className="flex flex-wrap items-center justify-between gap-3 border border-gse-cyan/50 bg-gse-cyan/10 px-4 py-3 text-xs leading-5 text-ion-1"
              >
                <span>
                  Single-slate checkout opens once pregame injury, line-move, and final verification
                  checks clear. Inspect live market edges now or join free pre-inactives alerts below.
                </span>
                <span className="flex flex-wrap items-center gap-4 font-numerals font-semibold uppercase tracking-[0.12em]">
                  <Link href="/ev" className="text-gse-cyan underline underline-offset-4 hover:text-gse-white">
                    Open Free /ev Scanner -&gt;
                  </Link>
                  <a href="#offer-email-capture" className="text-gse-gold underline underline-offset-4 hover:text-gse-white">
                    Get Free Pre-Inactives Alerts -&gt;
                  </a>
                </span>
              </div>
            ) : null}

            {/* Two clear focal doors: zero competing button wall */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <TrackedCheckoutLink
                href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
                data-whop-plan="plan_sJD1XkNEFaPS4"
                data-whop-url={SUNDAY_CREDIT_BACK_WHOP_URL}
                surface="packages_hero"
                packageSlug="sunday-full-slate-pack"
                plan="credit-back"
                ctaLabel="unlock_sunday_credit_back_hero"
                className="flex min-h-[52px] items-center justify-between bg-gse-gold px-5 py-3 font-numerals text-xs font-bold uppercase tracking-[0.14em] text-gse-obsidian transition hover:opacity-90 focus:outline-none focus:ring-2 focus:ring-plasma"
              >
                <span>Unlock Sunday Credit-Back Pack</span>
                <span className="ml-3 rounded bg-gse-obsidian/15 px-2 py-0.5 text-[11px] font-bold">
                  $39 | Full Upgrade Credit
                </span>
              </TrackedCheckoutLink>

              <TrackedCheckoutLink
                href={FREE_WAR_ROOM_WHOP_URL}
                target="_blank"
                rel="noopener noreferrer"
                eventName="free_war_room_clicked"
                surface="packages_hero"
                packageSlug="free-war-room"
                plan="free"
                ctaLabel="join_free_whop_war_room_hero"
                className="flex min-h-[52px] items-center justify-between border border-gse-cyan bg-gse-cyan/15 px-5 py-3 font-numerals text-xs font-bold uppercase tracking-[0.14em] text-gse-cyan transition hover:bg-gse-cyan hover:text-gse-obsidian"
              >
                <span>Join Free Whop War Room</span>
                <span className="ml-3 text-[11px] font-semibold">
                  $0 Live Drops &amp; Receipts -&gt;
                </span>
              </TrackedCheckoutLink>
            </div>

            {/* Compact secondary routes */}
            <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-gse-border/70 pt-3 font-numerals text-xs uppercase tracking-[0.12em]">
              <TrackedCheckoutLink
                href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
                data-whop-plan="plan_uQBNjfb1VOsWu"
                data-whop-url={REST_OF_SEASON_WHOP_URL}
                surface="packages_hero_secondary"
                packageSlug="season-membership"
                plan="rest-of-season"
                ctaLabel="rest_of_season_149_hero"
                className="font-semibold text-gse-gold hover:text-gse-white"
              >
                Upgrade: $149 Rest-of-Season -&gt;
              </TrackedCheckoutLink>
              <TrackedCheckoutLink
                href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                surface="packages_hero_secondary"
                packageSlug="season-membership"
                plan="founding-monthly"
                ctaLabel="pro_founding_39_hero"
                className="font-semibold text-gse-cyan hover:text-gse-white"
              >
                Pro Founding | $39/mo -&gt;
              </TrackedCheckoutLink>
              <Link href="/record" className="rounded-sm text-ion-2 underline underline-offset-4 hover:text-gse-white focus:outline-none focus:ring-2 focus:ring-plasma">
                Inspect Public /record
              </Link>
              <Link href="/ev" className="text-ion-2 underline underline-offset-4 hover:text-gse-white">
                Free Live /ev Scanner
              </Link>
            </div>
          </div>

          <div
            data-testid="stage5-gate-band"
            role="status"
            aria-live="polite"
            aria-label={`Stage-5 publication gate status: ${gate.checkoutEnabled ? "open" : "closed"}. ${gate.officialPlayCount} official ${gate.officialPlayCount === 1 ? "play" : "plays"} cleared the five-stage check.`}
            className={`mt-8 flex flex-wrap items-center gap-x-4 gap-y-2 border px-4 py-3.5 ${
              gate.checkoutEnabled ? "border-mineral-hi bg-eclipse" : "border-plasma/60 bg-eclipse"
            }`}
          >
            <span className="flex items-center gap-2.5">
              <span
                aria-hidden="true"
                className={`inline-block h-2 w-2 ${gate.checkoutEnabled ? "bg-ion-white" : "bg-plasma"}`}
              />
              <span className={`${eyebrow} ${gate.checkoutEnabled ? "text-ion-white" : "text-plasma"}`}>
                Stage-5 gate | {gate.checkoutEnabled ? "open" : "closed"}
              </span>
            </span>
            <span className="font-numerals text-[11px] uppercase tracking-[0.18em] tabular-nums text-ion-2">
              {gate.officialPlayCount} official {gate.officialPlayCount === 1 ? "play" : "plays"} cleared
            </span>
            <span className="w-full text-sm leading-6 text-ion-1 sm:w-auto sm:flex-1">
              {gate.reason}{" "}
              <Link href="/ev" className="ml-3 text-xs font-semibold uppercase tracking-[0.12em] text-plasma underline hover:text-ion-white">
                Open Live +EV Scanner -&gt;
              </Link>{" "}
              <Link href="/picks" className="ml-3 text-xs font-semibold uppercase tracking-[0.12em] text-ion-white underline hover:text-plasma">
                View Sniper Card -&gt;
              </Link>
            </span>
          </div>
        </header>

        {/* Door 2 first: Featured Single-Slate Packs right above the fold */}
        <section id="pack-cards" aria-labelledby="door-2-heading" className="mt-12">
          <div>
            <p className={`${eyebrow} text-gse-gold`}>Door 2 | Single-Slate Packs (Featured First)</p>
            <h2 id="door-2-heading" className="mt-2 font-display text-3xl text-ion-white sm:text-4xl">
              Choose Your Football Pack ({activeSlate.slateLabel})
            </h2>
            <p className="mt-3 max-w-2xl text-base leading-7 text-ion-1">
              One-time Whop checkout with full upgrade credit toward Rest-of-Season or Pro. Pack
              checkout opens only when at least one Sniper play clears all five verification stages.
            </p>
          </div>

          <div className="mt-8 grid gap-6 lg:grid-cols-3">
            {orderedOffers.map((offer) => {
              const availability = slateAvailability.find((a) => a.offerSlug === offer.slug);
              return (
                <SingleSlateCard
                  key={offer.slug}
                  offer={offer}
                  gate={gate}
                  standardConfigured={availability?.standardConfigured ?? false}
                  creditBackConfigured={availability?.creditBackConfigured ?? false}
                />
              );
            })}
          </div>
        </section>

        {/* Door 1: Membership */}
        <section id="season-membership" aria-labelledby="door-1-heading" className="mt-16">
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
            <div>
              <p className={`${eyebrow} text-ion-2`}>Door 1 | Daily +EV &amp; Full Card</p>
              <h2 id="door-1-heading" className="mt-2 font-display text-3xl text-ion-white sm:text-4xl">
                GSE Pro &amp; Elite Membership
              </h2>
            </div>
            <span className={`${eyebrow} border border-plasma px-3 py-1.5 text-plasma`}>
              {FOUNDING_SEAT_COPY}
            </span>
          </div>

          <div className="mt-6 border border-mineral bg-eclipse">
            <div className="grid gap-0 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
              <div className="border-b border-mineral p-6 sm:p-8 lg:border-b-0 lg:border-r">
                <p className="text-base leading-7 text-ion-1">
                  Year-round sports market data and edge software: live PrizePicks &amp; Underdog +EV
                  edges across NFL, NBA, NHL, and CFB, the strict Sniper 5 NFL desk, and DraftKings
                  DFS cores verified against live market and injury feeds.
                </p>
                <ul className="mt-6 space-y-2.5 text-sm leading-6 text-ion-1">
                  <li className="flex gap-2.5"><span aria-hidden className="text-plasma">-</span>Real-time Multi-Sport +EV, Correlated 2-Leg Parlays &amp; Pick&apos;em Slip Builder</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-plasma">-</span>All single-slate Sniper 5 packs included automatically</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-plasma">-</span>DraftKings Classic &amp; Showdown optimal cores</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-plasma">-</span>30-Day Closing-Line Benchmark Pledge; cancel anytime</li>
                </ul>
              </div>
              <div className="p-6 sm:p-8">
                <p className={`${eyebrow} text-ion-2`}>Founding rate</p>
                <p className="mt-2 font-numerals text-5xl font-semibold tabular-nums text-ion-white">
                  ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(2)}
                  <span className="text-lg font-normal text-ion-2">/mo</span>
                </p>
                <p className="mt-2 text-sm leading-6 text-ion-2">
                  ${(MEMBERSHIP_PRICING.standardMonthlyCents / 100).toFixed(2)}/mo Elite | $
                  {(MEMBERSHIP_PRICING.restOfSeasonCents / 100).toFixed(0)} one-time rest of season + playoffs.
                </p>
                <p className="mt-4 border-t border-mineral pt-4 text-xs leading-5 text-ion-2">
                  Active Slate: {activeSlate.slateLabel} ({activeSlate.matchupsSummary}).
                </p>
              </div>
            </div>
            <div className="border-t border-mineral p-6 sm:p-8">
              <MembershipPlans gate={gate} availability={membershipAvailability} />
            </div>
          </div>
        </section>

        {/* Five-Stage Standard */}
        <section aria-labelledby="five-stage-heading" className="mt-16 border border-mineral bg-eclipse">
          <div className="border-b border-mineral p-6 sm:p-8">
            <p className={`${eyebrow} text-plasma`}>The standard behind both doors</p>
            <h2 id="five-stage-heading" className="mt-2 font-display text-2xl text-ion-white sm:text-3xl">
              Five stages. No forced action.
            </h2>
          </div>
          <ol className="grid gap-0 sm:grid-cols-2 lg:grid-cols-5">
            {FIVE_STAGES.map((stage, i) => (
              <li key={stage.title} className="border-b border-mineral p-6 last:border-b-0 sm:border-b-0 sm:border-r sm:last:border-r-0">
                <p className="font-numerals text-2xl tabular-nums text-plasma">
                  {String(i + 1).padStart(2, "0")}
                </p>
                <h3 className="mt-3 font-display text-lg text-ion-white">{stage.title}</h3>
                <p className="mt-2 text-sm leading-6 text-ion-2">{stage.body}</p>
              </li>
            ))}
          </ol>
        </section>

        <div id="offer-email-capture">
          <OfferEmailCaptureBar surface="packages" className="mt-12" />
        </div>

        {/* Record link */}
        <section className="mt-16 border border-mineral bg-eclipse p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
            <div className="max-w-2xl">
              <p className={`${eyebrow} text-ion-2`}>The verified record</p>
              <p className="mt-2 font-display text-2xl text-ion-white">
                Every pick, pass, and unit stays sealed in public view.
              </p>
              <p className="mt-2 text-sm leading-6 text-ion-1">
                Inspect our full historical archive and live Sniper 5 tracking before spending a dollar.
              </p>
            </div>
            <Link
              href="/record"
              className="border border-plasma px-6 py-3.5 font-numerals text-sm uppercase tracking-[0.18em] text-plasma transition-colors hover:bg-plasma hover:text-plasma-ink"
            >
              See the verified record -&gt;
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
