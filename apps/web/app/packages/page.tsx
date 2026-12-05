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
    "Simple Whop checkout for Galaxy Sports Edge: $39 Credit-Back Sunday Slate (7-day free same-tier replacement if it finishes even or down), $149 Rest-of-Season Pass, +EV Scanner, and Free Whop War Room.",
  alternates: {
    canonical: "/packages",
  },
  openGraph: {
    title: "$39 Credit-Back Sunday Slate & $149 Rest-of-Season | Galaxy Sports Edge",
    description:
      "Simple Whop checkout for $39 Credit-Back Sunday Slate (free same-tier replacement valid 7 days), $149 Rest-of-Season Pass, code SHARP20 takes the $29 Standard pack to $23.20 on your first payment (new users, all products), and public record at /record.",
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
      "1-click Whop checkout, code SHARP20 takes the $29 Standard pack to $23.20 on your first payment (new users, all products), 7-day same-tier Credit-Back rule, and public graded ledger at /record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=packages"],
  },
};

const eyebrow = "font-numerals text-[11px] uppercase tracking-[0.22em]";

const FIVE_STAGES: readonly { readonly title: string; readonly body: string }[] = [
  {
    title: "1. Injury & lineup check",
    body: "We verify fresh injury reports, starters, weather, and live odds before touching a game.",
  },
  {
    title: "2. Shop every sportsbook",
    body: "We compare PrizePicks, Underdog, and soft sportsbooks against sharp market prices.",
  },
  {
    title: "3. Trap & decoy filter",
    body: "Any line that looks too good to be true pauses for a hidden-injury and role check.",
  },
  {
    title: "4. Safety margin check",
    body: "Even our conservative low-end estimate still has to beat the sportsbook price.",
  },
  {
    title: "5. Honest play cap (3-8/wk)",
    body: "Max 3-8 official plays per week (1 per game max). If nothing clears, we sit out.",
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
  // Closed offers (forSale: false, e.g. the finished Holiday slate) never render.
  const orderedOffers = [...TWO_DOOR_PACK_OFFERS]
    .filter((offer) => offer.forSale !== false)
    .sort((a, b) =>
      a.slug === "sunday-full-slate-pack" ? -1 : b.slug === "sunday-full-slate-pack" ? 1 : 0,
    );
  const slateAvailability = singleSlateCheckoutAvailability();
  const membershipAvailability = membershipCheckoutAvailability();
  const packagesJsonLd = serializeJsonLdForScriptTag(buildRouteJsonLdGraph("/packages"));

  return (
    <div className="relative min-h-screen bg-carbon text-ion-white">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: packagesJsonLd }}
      />
      <Nav />
      <main id="main-content" className="mx-auto w-full max-w-6xl px-4 pb-16 pt-10 sm:px-6 sm:pt-14 lg:px-8">
        <header className="scroll-mt-32 border-b border-mineral pb-10">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="inline-flex items-center gap-2 rounded-full border border-signal/35 bg-signal/10 px-3.5 py-1.5 font-numerals text-[13px] font-semibold uppercase tracking-[0.12em] text-signal-soft sm:text-sm">
              <span className="h-2 w-2 rounded-full bg-signal" />
              {activeSlate.headerLabel}
            </p>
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
              className="inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-md border border-ion-2/70 bg-eclipse px-4 py-2 font-numerals text-[13px] font-bold uppercase tracking-[0.12em] text-ion-white transition-colors hover:border-plasma hover:text-caution sm:w-auto"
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
          <p className="mt-5 max-w-2xl text-base leading-relaxed text-ion-white/90 sm:text-lg">
            Pick one simple option: join{" "}
            <strong className="text-ion-white">GSE Pro Founding ($39/mo)</strong> or{" "}
            <strong className="font-bold text-caution">$149 Rest-of-Season</strong> for daily tools, grab a
            weekend pack with code{" "}
            <strong className="rounded border border-caution/50 bg-caution/15 px-1.5 py-0.5 font-mono text-sm font-bold text-caution">
              {ACTIVE_PRE_KICKOFF_PROMO_CODE}
            </strong>{" "}
            (20 percent off your first payment, new users, all products) on Standard ($29 -&gt; $23.20), or start free in our{" "}
            <strong className="text-ion-white">$0 Whop War Room</strong>.
          </p>

          <div
            aria-label="How To Pick in 10 Seconds"
            className="mt-6 grid gap-3 sm:grid-cols-3"
          >
            <div className="rounded-lg border border-mineral-hi border-l-2 border-l-plasma bg-eclipse p-5">
              <p className="flex items-center gap-2 text-sm font-bold uppercase tracking-[0.1em] text-ion-white">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded border border-caution/50 bg-caution/15 font-mono text-xs font-bold text-caution">
                  1
                </span>
                Start Free
              </p>
              <p className="mt-2 text-[15px] leading-6 text-ion-white/90">
                Start in the Free Whop War Room ($0) or browse live price gaps on /ev.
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
                Pick a Sunday Pack ($29 Standard or $39 Credit-Back with 7-day free replacement).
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
                Join Pro ($39/mo) or grab $149 Rest-of-Season through the Super Bowl.
              </p>
            </div>
          </div>

          <div
            data-testid="tonight-kickoff-urgent-bar"
            className="mt-7 flex flex-col gap-4 rounded-lg border border-mineral-hi bg-eclipse p-6"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="text-sm font-bold tracking-wide text-ion-white sm:text-base">
                  {activeSlate.slateLabel} - Fast Whop Checkout
                </span>
                <span
                  data-testid="packages-sharp20-badge"
                  className="rounded border border-caution/60 bg-caution/15 px-3.5 py-1.5 font-mono text-[13px] font-bold uppercase tracking-wide text-caution sm:text-sm"
                >
                  Code {ACTIVE_PRE_KICKOFF_PROMO_CODE} - $29 Standard Drops to $23.20 (Save $5.80; First Payment, New Users, All Products)
                </span>
              </div>
              <span className="font-numerals text-[13px] leading-relaxed text-ion-1">
                $39 Credit-Back Sunday Slate: if it finishes even or down, get a free same-tier replacement pack for 7 days (use it or lose it; does not apply toward $149 Rest-of-Season)
              </span>
            </div>

            {searchParams?.checkout === "closed" || checkoutClosedBanner ? (
              <div
                role="status"
                aria-live="polite"
                data-testid="packages-checkout-closed-banner"
                className="flex flex-wrap items-center justify-between gap-3 border-t border-mineral bg-carbon/70 px-4 py-3 text-sm leading-6 text-ion-white/90"
              >
                <span>
                  Single-slate checkout opens once pregame injury, line-move, and final verification
                  checks clear. Pro Founding ($39/mo) and Live /ev tools are open right now.
                </span>
                <span className="flex flex-wrap items-center gap-4 font-numerals font-semibold uppercase tracking-[0.1em]">
                  <Link href="/ev" className="inline-flex min-h-[44px] items-center text-[13px] font-bold text-caution underline underline-offset-4 hover:text-ion-white">
                    Open Free /ev Scanner -&gt;
                  </Link>
                  <a href="#offer-email-capture" className="inline-flex min-h-[44px] items-center text-[13px] text-ion-white underline underline-offset-4 hover:text-caution">
                    Get Free Pre-Inactives Alerts -&gt;
                  </a>
                </span>
              </div>
            ) : null}

            {/* Two clear focal doors aligned with live gate status */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {gate.checkoutEnabled ? (
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
                  data-whop-plan="plan_sJD1XkNEFaPS4"
                  data-whop-url={SUNDAY_CREDIT_BACK_WHOP_URL}
                  surface="packages_hero"
                  packageSlug="sunday-full-slate-pack"
                  plan="credit-back"
                  ctaLabel="unlock_sunday_credit_back_hero"
                  className="flex min-h-[52px] items-center justify-between rounded bg-plasma px-5 py-3 font-numerals text-sm font-extrabold uppercase tracking-wider text-carbon transition hover:bg-plasma-glow focus:outline-none focus:ring-2 focus:ring-plasma"
                >
                  <span>Unlock Sunday Credit-Back Pack</span>
                  <span className="ml-3 rounded bg-carbon/15 px-2 py-0.5 text-xs font-bold">
                    $39 - 7-Day Free Replacement
                  </span>
                </TrackedCheckoutLink>
              ) : (
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                  surface="packages_hero"
                  packageSlug="season-membership"
                  plan="founding-monthly"
                  ctaLabel="pro_founding_39_hero"
                  className="flex min-h-[52px] items-center justify-between rounded bg-plasma px-5 py-3 font-numerals text-sm font-extrabold uppercase tracking-wider text-carbon transition hover:bg-plasma-glow focus:outline-none focus:ring-2 focus:ring-plasma"
                >
                  <span>Start GSE Pro Founding [Live Now]</span>
                  <span className="ml-3 rounded bg-carbon/15 px-2 py-0.5 text-xs font-bold">
                    $39/mo | Live /ev + DFS
                  </span>
                </TrackedCheckoutLink>
              )}

              <TrackedCheckoutLink
                href={FREE_WAR_ROOM_WHOP_URL}
                target="_blank"
                rel="noopener noreferrer"
                eventName="free_war_room_clicked"
                surface="packages_hero"
                packageSlug="free-war-room"
                plan="free"
                ctaLabel="join_free_whop_war_room_hero"
                className="flex min-h-[52px] items-center justify-between rounded border border-ion-2/70 bg-carbon px-5 py-3 font-numerals text-sm font-bold uppercase tracking-wider text-ion-white transition hover:border-plasma"
              >
                <span>Join Free Whop War Room</span>
                <span className="ml-3 text-xs font-semibold text-ion-1">
                  $0 Live Drops &amp; Receipts -&gt;
                </span>
              </TrackedCheckoutLink>
            </div>

            {/* Compact secondary routes */}
            <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-mineral pt-3 font-numerals text-xs uppercase tracking-[0.12em]">
              <TrackedCheckoutLink
                href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
                data-whop-plan="plan_uQBNjfb1VOsWu"
                data-whop-url={REST_OF_SEASON_WHOP_URL}
                surface="packages_hero_secondary"
                packageSlug="season-membership"
                plan="rest-of-season"
                ctaLabel="rest_of_season_149_hero"
                className="font-bold text-caution underline decoration-caution/60 underline-offset-4 hover:text-ion-white"
              >
                $149 Rest-of-Season Pass -&gt;
              </TrackedCheckoutLink>
              {!gate.checkoutEnabled ? (
                <TrackedCheckoutLink
                  href={FREE_WAR_ROOM_WHOP_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  eventName="free_war_room_clicked"
                  surface="packages_hero_secondary"
                  packageSlug="free-war-room"
                  plan="free"
                  ctaLabel="start_free_war_room_hero"
                  className="font-semibold text-ion-1 hover:text-ion-white"
                >
                  Start Free - $0 Whop War Room -&gt;
                </TrackedCheckoutLink>
              ) : (
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                  surface="packages_hero_secondary"
                  packageSlug="season-membership"
                  plan="founding-monthly"
                  ctaLabel="pro_founding_39_hero"
                  className="font-semibold text-ion-1 hover:text-ion-white"
                >
                  Pro Founding | $39/mo -&gt;
                </TrackedCheckoutLink>
              )}
              <Link href="/record" className="rounded-sm text-ion-1 underline underline-offset-4 hover:text-ion-white focus:outline-none focus:ring-2 focus:ring-plasma">
                Inspect Public /record
              </Link>
              <Link href="/ev" className="text-ion-1 underline underline-offset-4 hover:text-ion-white">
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
              gate.checkoutEnabled ? "border-mineral-hi bg-eclipse" : "border-caution/60 bg-eclipse"
            }`}
          >
            <span className="flex items-center gap-2.5">
              <span
                aria-hidden="true"
                className={`inline-block h-2 w-2 ${gate.checkoutEnabled ? "bg-ion-white" : "bg-caution"}`}
              />
              <span className={`font-mono text-xs font-bold uppercase tracking-[0.16em] ${gate.checkoutEnabled ? "text-ion-white" : "text-caution"}`}>
                Stage-5 gate | {gate.checkoutEnabled ? "open" : "closed"}
              </span>
            </span>
            <span className="font-numerals text-xs uppercase tracking-[0.14em] tabular-nums text-ion-1">
              {gate.officialPlayCount} official {gate.officialPlayCount === 1 ? "play" : "plays"} cleared
            </span>
            <span className="w-full text-sm leading-6 text-ion-white/90 sm:w-auto sm:flex-1">
              {gate.reason}{" "}
              <Link href="/ev" className="ml-3 text-xs font-bold uppercase tracking-[0.12em] text-caution underline hover:text-ion-white">
                Open Live +EV Scanner -&gt;
              </Link>{" "}
              <Link href="/picks" className="ml-3 text-xs font-bold uppercase tracking-[0.12em] text-ion-white underline hover:text-caution">
                View Galaxy Picks -&gt;
              </Link>
            </span>
          </div>
        </header>

        {/* Door 2 first: Featured Single-Slate Packs right above the fold */}
        <section id="pack-cards" aria-labelledby="door-2-heading" className="mt-12 scroll-mt-32">
          <div>
            <p className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-caution">
              Galaxy Sports Edge - Single-Slate Packs
            </p>
            <h2 id="door-2-heading" className="mt-2 font-display text-3xl text-ion-white sm:text-4xl">
              Choose Your Football Pack ({activeSlate.slateLabel})
            </h2>
            <p className="mt-3 max-w-2xl text-base leading-relaxed text-ion-white/90">
              One-time Whop checkout. Choose Credit-Back for a free same-tier replacement pack valid
              for 7 days if the slate finishes even or down (use it or lose it; does not apply toward
              the $149 Rest-of-Season pass).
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
        <section id="season-membership" aria-labelledby="door-1-heading" className="mt-16 scroll-mt-32">
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
            <div>
              <p className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-caution">
                Galaxy Sports Edge - Monthly &amp; Season Plans
              </p>
              <h2 id="door-1-heading" className="mt-2 font-display text-3xl text-ion-white sm:text-4xl">
                GSE Pro &amp; Elite Membership
              </h2>
            </div>
            <span className="rounded border border-caution/60 bg-caution/15 px-3 py-1.5 font-mono text-xs font-bold uppercase tracking-[0.14em] text-caution">
              {FOUNDING_SEAT_COPY}
            </span>
          </div>

          <div className="mt-6 border border-mineral bg-eclipse">
            <div className="grid gap-0 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
              <div className="border-b border-mineral p-6 sm:p-8 lg:border-b-0 lg:border-r">
                <p className="text-base leading-relaxed text-ion-white/90">
                  Year-round sports tools in one place: live PrizePicks &amp; Underdog price gaps
                  across NFL, NBA, NHL, and CFB, weekly Galaxy Picks, and DraftKings DFS lineups.
                </p>
                <ul className="mt-6 space-y-2.5 text-sm leading-6 text-ion-white/90">
                  <li className="flex gap-2.5"><span aria-hidden className="text-caution">-</span>Live PrizePicks &amp; Underdog Price Gaps, Correlated 2-Leg Parlays &amp; Pick&apos;em Builder</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-caution">-</span>All weekly Galaxy Picks packs included automatically</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-caution">-</span>DraftKings Classic &amp; Showdown lineups</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-caution">-</span>30-Day Closing-Line Benchmark Pledge; cancel anytime</li>
                </ul>
              </div>
              <div className="p-6 sm:p-8">
                <p className={`${eyebrow} text-ion-1`}>Founding rate</p>
                <p className="mt-2 font-numerals text-5xl font-semibold tabular-nums text-ion-white">
                  ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(2)}
                  <span className="text-lg font-normal text-ion-1">/mo</span>
                </p>
                <p className="mt-2 text-sm leading-6 text-ion-1">
                  ${(MEMBERSHIP_PRICING.standardMonthlyCents / 100).toFixed(2)}/mo Elite | $
                  {(MEMBERSHIP_PRICING.restOfSeasonCents / 100).toFixed(0)} one-time rest of season + playoffs.
                </p>
                <p className="mt-4 border-t border-mineral pt-4 text-xs leading-5 text-ion-1">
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
        <section aria-labelledby="five-stage-heading" className="mt-16 scroll-mt-32 border border-mineral bg-eclipse">
          <div className="border-b border-mineral p-6 sm:p-8">
            <p className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-caution">
              The standard behind both doors
            </p>
            <h2 id="five-stage-heading" className="mt-2 font-display text-2xl text-ion-white sm:text-3xl">
              Five stages. No forced action.
            </h2>
          </div>
          <ol className="grid gap-0 sm:grid-cols-2 lg:grid-cols-5">
            {FIVE_STAGES.map((stage, i) => (
              <li key={stage.title} className="border-b border-mineral p-6 last:border-b-0 sm:border-b-0 sm:border-r sm:last:border-r-0">
                <p className="font-numerals text-2xl font-bold tabular-nums text-caution">
                  {String(i + 1).padStart(2, "0")}
                </p>
                <h3 className="mt-3 font-display text-lg text-ion-white">{stage.title}</h3>
                <p className="mt-2 text-sm leading-6 text-ion-1">{stage.body}</p>
              </li>
            ))}
          </ol>
        </section>

        <div id="offer-email-capture" className="scroll-mt-32">
          <OfferEmailCaptureBar surface="packages" className="mt-12" />
        </div>

        {/* Record link */}
        <section className="mt-16 scroll-mt-32 border border-mineral bg-eclipse p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
            <div className="max-w-2xl">
              <p className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-caution">
                The verified record
              </p>
              <p className="mt-2 font-display text-2xl text-ion-white">
                Every pick, pass, and unit stays sealed in public view.
              </p>
              <p className="mt-2 text-sm leading-6 text-ion-white/90">
                Inspect our full public archive and live Galaxy Picks tracking before spending a dollar.
              </p>
            </div>
            <Link
              href="/record"
              className="rounded border border-caution/70 px-6 py-3.5 font-numerals text-sm font-bold uppercase tracking-[0.16em] text-caution transition-colors hover:bg-caution hover:text-carbon"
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
