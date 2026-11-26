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
import {
  buildRouteJsonLdGraph,
  serializeJsonLdForScriptTag,
} from "@/lib/governance/gse_seo_wcag22_and_posthog_516325_pack";
import { SingleSlateCard, MembershipPlans } from "./_components/two-door-checkout";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Pro Membership & Auto-Rotating Slate Packs | Galaxy Sports Edge" },
  description:
    "Unified Whop checkout for Galaxy Sports Edge: continuous multi-sport +EV Scanner & Sniper 5 Pro Membership, or Stage-5 gated single-slate NFL packs with free pass reasoning.",
  openGraph: {
    title: "Thanksgiving Tripleheader ($14) & Week 12 NFL Packs | Galaxy Sports Edge",
    description:
      "1-click Whop checkout with 72-hour upgrade credit toward $39/mo Pro Founding. Public graded ledger on /record.",
    url: "https://www.galaxysportsedge.com/packages",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=packages&v=20261126-w12",
        width: 1200,
        height: 630,
        alt: "Thanksgiving Tripleheader ($14) & Week 12 NFL Packs",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Thanksgiving Tripleheader ($14) & Week 12 NFL Packs | Galaxy Sports Edge",
    description:
      "1-click Whop checkout with 72-hour upgrade credit toward $39/mo Pro Founding. Public graded ledger on /record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=packages&v=20261126-w12"],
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

export default async function PackagesPage(): Promise<JSX.Element> {
  const gate = await getStage5GateStatus();
  const activeSlate = getActiveSlateMeta();
  const slateAvailability = singleSlateCheckoutAvailability();
  const membershipAvailability = membershipCheckoutAvailability();
  const packagesJsonLd = serializeJsonLdForScriptTag(buildRouteJsonLdGraph("/packages"));

  return (
    <div className="relative min-h-screen bg-obsidian text-ion-white">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: packagesJsonLd }}
      />
      <Nav />
      <main id="main-content" className="mx-auto w-full max-w-6xl px-4 pb-24 pt-14 sm:px-6">
        <header className="border-b border-mineral pb-10">
          <p className={`${eyebrow} text-plasma`}>{activeSlate.headerLabel}</p>
          <h1 className="mt-4 max-w-3xl font-display text-4xl leading-[1.05] text-ion-white sm:text-6xl">
            Two doors. One standard.
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-7 text-ion-1 sm:text-lg">
            Join GSE Pro for year-round multi-sport +EV scanning and DraftKings DFS cores, or unlock an
            auto-rotating NFL single-slate pack when plays clear all five Sniper checks. Every passed
            slate is published free.
          </p>

          <div
            data-testid="tonight-kickoff-urgent-bar"
            className="mt-7 flex flex-wrap items-center gap-3 border border-plasma/50 bg-eclipse p-4"
          >
            <span className={`${eyebrow} text-plasma`}>Thanksgiving Tripleheader · Live 1-Click Checkout</span>
            <div className="flex flex-wrap gap-2.5 sm:ml-auto">
              <a
                href="/api/packages/checkout?packageSlug=thanksgiving-5game-pack"
                className="bg-plasma px-4 py-2.5 font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-plasma-ink hover:bg-plasma-glow"
              >
                Thanksgiving 5-Game · $14
              </a>
              <a
                href="/api/packages/checkout?packageSlug=primetime-showdown-pack"
                className="border border-plasma px-4 py-2.5 font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-ion-white hover:bg-plasma/20"
              >
                Primetime Showdown · $9
              </a>
              <a
                href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                className="border border-mineral-hi px-4 py-2.5 font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-ion-white hover:border-plasma"
              >
                Pro Founding · $39/mo
              </a>
              <Link
                href="/ev"
                className="border border-mineral px-4 py-2.5 font-numerals text-xs uppercase tracking-[0.14em] text-ion-2 hover:border-plasma hover:text-ion-white"
              >
                Free Live /ev
              </Link>
              <a
                href="https://whop.com/checkout/plan_vrJX4trKVp9Qs"
                target="_blank"
                rel="noopener noreferrer"
                className="border border-mineral px-4 py-2.5 font-numerals text-xs uppercase tracking-[0.14em] text-ion-2 hover:border-plasma hover:text-ion-white"
              >
                $0 Proof Room
              </a>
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
                Stage-5 gate · {gate.checkoutEnabled ? "open" : "closed"}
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

        {/* Door 1: Membership */}
        <section id="season-membership" aria-labelledby="door-1-heading" className="mt-14">
          <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
            <div>
              <p className={`${eyebrow} text-ion-2`}>Door 1 · Daily +EV &amp; Full Card</p>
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
                  DFS cores with zero stale placeholder data.
                </p>
                <ul className="mt-6 space-y-2.5 text-sm leading-6 text-ion-1">
                  <li className="flex gap-2.5"><span aria-hidden className="text-plasma">-</span>Real-time Multi-Sport +EV &amp; Correlated Pick&apos;em Slip Builder</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-plasma">-</span>All single-slate Sniper 5 packs included automatically</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-plasma">-</span>DraftKings Classic &amp; Showdown optimal cores</li>
                  <li className="flex gap-2.5"><span aria-hidden className="text-plasma">-</span>30-Day Positive-CLV Pledge; cancel anytime</li>
                </ul>
              </div>
              <div className="p-6 sm:p-8">
                <p className={`${eyebrow} text-ion-2`}>Founding rate</p>
                <p className="mt-2 font-numerals text-5xl font-semibold tabular-nums text-ion-white">
                  ${(MEMBERSHIP_PRICING.foundingMonthlyCents / 100).toFixed(2)}
                  <span className="text-lg font-normal text-ion-2">/mo</span>
                </p>
                <p className="mt-2 text-sm leading-6 text-ion-2">
                  ${(MEMBERSHIP_PRICING.standardMonthlyCents / 100).toFixed(2)}/mo Elite · $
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

        {/* Door 2: Single-Slate Auto-Rotating Packs (Unified Whop Checkout) */}
        <section id="pack-cards" aria-labelledby="door-2-heading" className="mt-16">
          <div>
            <p className={`${eyebrow} text-ion-2`}>Door 2 · Single-Slate Packs</p>
            <h2 id="door-2-heading" className="mt-2 font-display text-3xl text-ion-white sm:text-4xl">
              Single-Slate Packs ({activeSlate.slateLabel})
            </h2>
            <p className="mt-3 max-w-2xl text-base leading-7 text-ion-1">
              One-time Whop checkout with 72-hour $9 upgrade credit toward Pro. Pack checkout opens
              only when at least one Sniper play clears all five verification stages.
            </p>
          </div>

          <div className="mt-8 grid gap-6 lg:grid-cols-3">
            {TWO_DOOR_PACK_OFFERS.map((offer) => {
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
