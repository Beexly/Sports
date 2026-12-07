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
  title: { absolute: "Slate Packs & Pro Membership | Galaxy Sports Edge" },
  description:
    "Simple Whop checkout for Sunday Slate Credit-Back packs, Rest-of-Season Pass, +EV Scanner, and Free War Room. Public ledger at /record.",
  alternates: {
    canonical: "/packages",
  },
  openGraph: {
    title: "Slate Packs & Pro Membership | Galaxy Sports Edge",
    description:
      "Simple Whop checkout for Sunday Slate Credit-Back packs, Rest-of-Season Pass, and code SHARP20 for new users. Public graded ledger at /record.",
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
    title: "Slate Packs & Pro Membership | Galaxy Sports Edge",
    description:
      "1-click Whop checkout, code SHARP20 for new users, 7-day same-tier Credit-Back rule, and public graded ledger at /record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=packages"],
  },
};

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

export default async function PackagesPage(props: {
  searchParams?: { [key: string]: string | string[] | undefined };
}): Promise<JSX.Element> {
  const searchParams = props?.searchParams;
  const gate = await getStage5GateStatus();
  const activeSlate = getActiveSlateMeta();
  const rawCheckoutQuery = searchParams?.checkout;
  const checkoutQuery = Array.isArray(rawCheckoutQuery) ? rawCheckoutQuery[0] : rawCheckoutQuery;
  // Closed offers (forSale: false, e.g. the finished Holiday slate) never render.
  const orderedOffers = [...TWO_DOOR_PACK_OFFERS]
    .filter((offer) => offer.forSale !== false)
    .sort((a, b) =>
      a.slug === "sunday-full-slate-pack" ? -1 : b.slug === "sunday-full-slate-pack" ? 1 : 0,
    );
  const slateAvailability = singleSlateCheckoutAvailability();
  const membershipAvailability = membershipCheckoutAvailability();
  const packagesJsonLd = serializeJsonLdForScriptTag(
    buildRouteJsonLdGraph("/packages", { includeGlobalNodes: false, includeFaq: false })
  );

  return (
    <div className="relative min-h-screen bg-carbon text-ion-white">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: packagesJsonLd }}
      />
      <Nav />
      <main id="main-content" className="mx-auto w-full max-w-6xl px-4 pb-16 pt-8 sm:px-6 sm:pt-10 lg:px-8">
        {(checkoutQuery === "closed" || checkoutQuery === "unavailable") && (
          <div
            data-testid="checkout-query-status-banner"
            role="status"
            aria-live="polite"
            className="mb-6 rounded-lg border border-caution/60 bg-eclipse px-4 py-3 text-sm leading-6 text-ion-white"
          >
            {checkoutQuery === "closed"
              ? "That single-slate checkout window is paused or closed. Pro ($39/mo), Elite ($79/mo), and Rest-of-Season ($149) memberships remain open below, and nothing has been charged."
              : "Checkout for that tier is still being set up. Nothing has been charged -- choose an active membership plan below or join the Free Whop War Room."}
          </div>
        )}
        <header className="scroll-mt-32 border-b border-mineral pb-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="inline-flex items-center gap-2 font-numerals text-[13px] font-semibold uppercase tracking-[0.12em] text-signal-soft sm:text-sm">
              <span aria-hidden="true" className="h-2 w-2 rounded-full bg-signal" />
              {activeSlate.headerLabel}
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <span className="rounded-md border border-caution/50 bg-caution/10 px-3 py-1 font-mono text-[13px] font-semibold text-caution">
                Code {ACTIVE_PRE_KICKOFF_PROMO_CODE}: $5.80 off first payment ($29 -&gt; $23.20)
              </span>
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
                className="inline-flex min-h-[44px] items-center justify-center rounded-md border border-mineral-hi bg-eclipse px-4 py-2 font-numerals text-[13px] font-bold uppercase tracking-[0.1em] text-ion-white transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-plasma hover:bg-titanium hover:text-caution focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-plasma focus-visible:ring-offset-2 focus-visible:ring-offset-obsidian"
              >
                Free Whop War Room ($0)
              </TrackedCheckoutLink>
            </div>
          </div>
          <PackagesHeadline
            defaultHeadline="Two doors. One standard."
            slateLabel={activeSlate.slateLabel}
            week={activeSlate.week}
            officialPlayCount={gate.officialPlayCount}
            checkoutEnabled={gate.checkoutEnabled}
          />
          <p className="mt-4 max-w-2xl text-pretty text-base leading-relaxed text-ion-1">
            Pick a single weekend pack below (including the{" "}
            <strong className="text-ion-white">$39 Credit-Back Sunday Slate</strong>) or join{" "}
            <strong className="text-ion-white">GSE Pro Founding ($39/mo)</strong> /{" "}
            <strong className="text-caution">$149 Rest-of-Season</strong> for full daily tools.
          </p>

          <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {gate.checkoutEnabled ? (
              <TrackedCheckoutLink
                href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
                data-whop-plan="plan_sJD1XkNEFaPS4"
                data-whop-url={SUNDAY_CREDIT_BACK_WHOP_URL}
                surface="packages_hero"
                packageSlug="sunday-full-slate-pack"
                plan="credit-back"
                ctaLabel="unlock_sunday_credit_back_hero"
                className="flex min-h-[52px] w-full flex-wrap items-center justify-between gap-2 rounded-md bg-plasma px-5 py-3 font-numerals text-sm font-extrabold uppercase tracking-[0.08em] text-plasma-ink transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:bg-plasma-glow focus:outline-none focus:ring-2 focus:ring-plasma focus:ring-offset-2 focus:ring-offset-obsidian"
              >
                <span>Unlock Sunday Credit-Back</span>
                <span className="whitespace-nowrap text-[13px] font-bold text-plasma-ink">
                  $39 - 7-Day Replacement
                </span>
              </TrackedCheckoutLink>
            ) : (
              <TrackedCheckoutLink
                href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                surface="packages_hero"
                packageSlug="season-membership"
                plan="founding-monthly"
                ctaLabel="pro_founding_39_hero"
                className="flex min-h-[52px] w-full flex-wrap items-center justify-between gap-2 rounded-md bg-plasma px-5 py-3 font-numerals text-sm font-extrabold uppercase tracking-[0.08em] text-plasma-ink transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:bg-plasma-glow focus:outline-none focus:ring-2 focus:ring-plasma focus:ring-offset-2 focus:ring-offset-obsidian"
              >
                <span>Start GSE Pro Founding</span>
                <span className="whitespace-nowrap text-[13px] font-bold text-plasma-ink">
                  $39/mo | /ev + DFS
                </span>
              </TrackedCheckoutLink>
            )}

            <TrackedCheckoutLink
              href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
              data-whop-plan="plan_uQBNjfb1VOsWu"
              data-whop-url={REST_OF_SEASON_WHOP_URL}
              surface="packages_hero"
              packageSlug="season-membership"
              plan="rest-of-season"
              ctaLabel="rest_of_season_149_hero"
              className="flex min-h-[52px] w-full flex-wrap items-center justify-between gap-2 rounded-md border border-mineral-hi bg-eclipse px-5 py-3 font-numerals text-sm font-bold uppercase tracking-[0.08em] text-ion-white transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-plasma hover:bg-titanium focus:outline-none focus:ring-2 focus:ring-plasma focus:ring-offset-2 focus:ring-offset-obsidian"
            >
              <span>$149 Rest-of-Season + Playoffs</span>
              <span className="whitespace-nowrap text-[13px] font-semibold text-signal-soft">
                One-time access -&gt;
              </span>
            </TrackedCheckoutLink>
          </div>

          <div
            data-testid="stage5-gate-band"
            role="status"
            aria-live="polite"
            aria-label={`Stage-5 publication gate status: ${gate.checkoutEnabled ? "open" : "closed"}. ${gate.officialPlayCount} official ${gate.officialPlayCount === 1 ? "play" : "plays"} cleared the five-stage check.`}
            className={`mt-6 flex flex-col gap-3 rounded-[14px] border px-5 py-4 lg:flex-row lg:items-center lg:justify-between ${
              gate.checkoutEnabled ? "border-mineral-hi bg-eclipse" : "border-caution/60 bg-eclipse"
            }`}
          >
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                <span className="flex items-center gap-2.5">
                  <span
                    aria-hidden="true"
                    className={`inline-block h-2 w-2 rounded-full ${gate.checkoutEnabled ? "bg-signal" : "bg-caution"}`}
                  />
                  <span
                    className={`font-mono text-[13px] font-bold uppercase tracking-[0.14em] ${
                      gate.checkoutEnabled ? "text-ion-white" : "text-caution"
                    }`}
                  >
                    Stage-5 gate | {gate.checkoutEnabled ? "open" : "closed"}
                  </span>
                </span>
                <span className="font-numerals text-[13px] font-medium uppercase tracking-[0.12em] tabular-nums text-ion-1">
                  {gate.officialPlayCount} official {gate.officialPlayCount === 1 ? "play" : "plays"} cleared
                </span>
              </div>
              <p className="text-sm leading-6 text-ion-1">{gate.reason}</p>
            </div>
            <div className="flex shrink-0 flex-wrap items-center gap-2.5">
              <Link
                href="/ev"
                className="inline-flex min-h-[44px] items-center whitespace-nowrap rounded-md border border-mineral-hi bg-obsidian px-3.5 py-2 font-numerals text-[13px] font-bold uppercase tracking-[0.1em] text-signal-soft transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-signal hover:bg-titanium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal"
              >
                Open Live +EV Scanner -&gt;
              </Link>
              <Link
                href="/picks"
                className="inline-flex min-h-[44px] items-center whitespace-nowrap rounded-md border border-mineral-hi bg-obsidian px-3.5 py-2 font-numerals text-[13px] font-bold uppercase tracking-[0.1em] text-ion-white transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-plasma hover:bg-titanium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-plasma"
              >
                View Galaxy Picks -&gt;
              </Link>
            </div>
          </div>
        </header>

        {(() => {
          const singleSlateSection = (
            <section id="pack-cards" aria-labelledby="door-2-heading" className="mt-14 scroll-mt-32">
              <div>
                <p className="font-mono text-[13px] font-semibold uppercase tracking-[0.14em] text-signal-soft">
                  Galaxy Sports Edge - Single-Slate Packs
                </p>
                <h2 id="door-2-heading" className="mt-2 text-balance font-display text-3xl leading-[1.05] tracking-[-0.02em] text-ion-white sm:text-4xl">
                  Choose Your Football Pack ({activeSlate.slateLabel})
                </h2>
                <p className="mt-2.5 max-w-2xl text-pretty text-[15px] leading-6 text-ion-1">
                  One-time Whop checkout. Credit-Back gives you a free same-tier replacement pack for 7 days
                  if the slate finishes even or down (use it or lose it; does not apply toward $149 Rest-of-Season).
                </p>
              </div>

              <div className="mt-7 grid gap-6 sm:grid-cols-2">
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
          );

          const membershipSection = (
            <section id="season-membership" aria-labelledby="door-1-heading" className="mt-16 scroll-mt-32">
              <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-3">
                <div>
                  <p className="font-mono text-[13px] font-semibold uppercase tracking-[0.14em] text-signal-soft">
                    Monthly &amp; Season Plans
                  </p>
                  <h2 id="door-1-heading" className="mt-2 text-balance font-display text-3xl leading-[1.05] tracking-[-0.02em] text-ion-white sm:text-4xl">
                    GSE Pro &amp; Elite Membership
                  </h2>
                  <p className="mt-2 text-pretty text-[15px] leading-6 text-ion-1">
                    Starts at ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(0)}/mo Founding -{" "}
                    <span>
                      Live Price Gaps, Correlated 2-Leg Parlays &amp; Pick&apos;em Builder, weekly Galaxy
                      Picks, and DraftKings DFS lineups.
                    </span>
                  </p>
                </div>
                <span className="rounded-md border border-mineral-hi bg-titanium px-3.5 py-2 font-mono text-[13px] font-semibold uppercase tracking-[0.12em] text-ion-white">
                  {FOUNDING_SEAT_COPY}
                </span>
              </div>

              <div className="mt-6 rounded-[14px] border border-mineral bg-eclipse p-5 sm:p-7">
                <MembershipPlans gate={gate} availability={membershipAvailability} />
              </div>
            </section>
          );

          const hasAnyAvailableSingleSlate =
            gate.checkoutEnabled &&
            orderedOffers.some((offer) => {
              const availability = slateAvailability.find((a) => a.offerSlug === offer.slug);
              return Boolean(
                availability?.standardConfigured || availability?.creditBackConfigured,
              );
            });

          return hasAnyAvailableSingleSlate ? (
            <>
              {singleSlateSection}
              {membershipSection}
            </>
          ) : (
            <>
              {membershipSection}
              {singleSlateSection}
            </>
          );
        })()}

        {/* Five-Stage Standard */}
        <section aria-labelledby="five-stage-heading" className="mt-16 scroll-mt-32 overflow-hidden rounded-[14px] border border-mineral bg-eclipse">
          <div className="border-b border-mineral p-6 sm:p-8">
            <p className="font-mono text-[13px] font-semibold uppercase tracking-[0.14em] text-ion-2">
              The standard behind both doors
            </p>
            <h2 id="five-stage-heading" className="mt-2 text-balance font-display text-2xl leading-[1.05] tracking-[-0.02em] text-ion-white sm:text-3xl">
              Five stages. No forced action.
            </h2>
          </div>
          <ol className="grid gap-px bg-mineral sm:grid-cols-2 lg:grid-cols-5">
            {FIVE_STAGES.map((stage, i) => (
              <li key={stage.title} className="bg-eclipse p-6">
                <p className="font-numerals text-2xl font-bold tabular-nums text-signal-soft">
                  {String(i + 1).padStart(2, "0")}
                </p>
                <h3 className="mt-3 font-display text-lg tracking-[-0.01em] text-ion-white">{stage.title}</h3>
                <p className="mt-2 text-sm leading-6 text-ion-1">{stage.body}</p>
              </li>
            ))}
          </ol>
        </section>

        <div id="offer-email-capture" className="scroll-mt-32">
          <OfferEmailCaptureBar surface="packages" className="mt-16" />
        </div>

        {/* Record link */}
        <section className="mt-16 scroll-mt-32 rounded-[14px] border border-mineral bg-eclipse p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
            <div className="max-w-2xl">
              <p className="font-mono text-[13px] font-semibold uppercase tracking-[0.14em] text-ion-2">
                The verified record
              </p>
              <p className="mt-2 text-balance font-display text-2xl leading-[1.1] tracking-[-0.02em] text-ion-white sm:text-3xl">
                Every pick, pass, and unit stays sealed in public view.
              </p>
              <p className="mt-2 text-pretty text-[15px] leading-6 text-ion-1">
                Inspect our full public archive and live Galaxy Picks tracking before spending a dollar.
              </p>
            </div>
            <Link
              href="/record"
              className="inline-flex min-h-[48px] w-full items-center justify-center whitespace-nowrap rounded-md border border-mineral-hi bg-obsidian px-6 py-3 font-numerals text-sm font-bold uppercase tracking-[0.12em] text-ion-white transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:border-plasma hover:bg-titanium focus:outline-none focus:ring-2 focus:ring-plasma sm:w-auto"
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
