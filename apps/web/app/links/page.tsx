import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
import { OfferEmailCaptureBar } from "@/components/conversion/offer-email-capture-bar";
import { buildUtmUrl } from "@/lib/analytics/utm-attribution";
import {
  ACTIVE_PRE_KICKOFF_PROMO_CODE,
  FREE_WAR_ROOM_WHOP_URL,
} from "@/lib/conversion/week12-primetime-config";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Official Links & Access Hub | Galaxy Sports Edge" },
  description:
    "Direct bio hub for Galaxy Sports Edge: active slate packages, $0 Whop War Room, live +EV line scanner, and public timestamped track record.",
  alternates: {
    canonical: "/links",
  },
  openGraph: {
    title: "Galaxy Sports Edge | Official Links & Access Hub",
    description:
      "Start with the $0 Whop War Room, inspect the public track record, check live +EV lines, or unlock active slate cards.",
    url: "https://www.galaxysportsedge.com/links",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=packages",
        width: 1200,
        height: 630,
        alt: "Galaxy Sports Edge Official Links and Access Hub",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Galaxy Sports Edge | Official Links & Access Hub",
    description:
      "Direct access to active slate passes, Free Whop War Room, live +EV scanner, and verified public ledger.",
    images: ["https://www.galaxysportsedge.com/api/og?page=packages"],
  },
};

function normalizeChannel(raw: string | undefined): string {
  if (!raw) return "bio";
  const cleaned = raw.trim().toLowerCase().replace(/[^a-z0-9_-]/g, "");
  return cleaned.length > 0 ? cleaned.slice(0, 32) : "bio";
}

export default async function LinksPage({
  searchParams,
}: {
  searchParams?: { utm_source?: string; src?: string; utm_campaign?: string };
} = {}): Promise<JSX.Element> {
  const sourceChannel = normalizeChannel(searchParams?.utm_source ?? searchParams?.src);
  const campaign = normalizeChannel(searchParams?.utm_campaign) || "bio_hub";
  const activeSlate = getActiveSlateMeta();
  const gate = await getStage5GateStatus();

  const utmParams = {
    source: sourceChannel,
    medium: "bio_hub",
    campaign,
  } as const;

  const packagesUrl = buildUtmUrl("/packages", { ...utmParams, content: "packages_primary" });
  const evUrl = buildUtmUrl("/ev", { ...utmParams, content: "ev_scanner" });
  const recordUrl = buildUtmUrl("/record", { ...utmParams, content: "public_record" });
  const freeRoomUrl = buildUtmUrl(FREE_WAR_ROOM_WHOP_URL, {
    ...utmParams,
    content: "free_war_room",
  });
  const proMonthlyCheckoutUrl = buildUtmUrl(
    "/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly",
    { ...utmParams, content: "pro_monthly_39" },
  );
  const rosCheckoutUrl = buildUtmUrl(
    "/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season",
    { ...utmParams, content: "rest_of_season_149" },
  );
  const sundayCreditBackCheckoutUrl = buildUtmUrl(
    "/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true",
    { ...utmParams, content: "sunday_credit_back_39" },
  );

  return (
    <div className="relative min-h-screen bg-carbon text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto w-full max-w-2xl px-4 pb-20 pt-10 sm:px-6">
        <header className="border-b border-mineral pb-7 text-center">
          <p className="font-numerals text-[11px] uppercase tracking-[0.22em] text-plasma">
            {activeSlate.headerLabel}
          </p>
          <h1 className="mt-3 font-display text-3xl leading-tight text-ion-white sm:text-4xl">
            Galaxy Sports Edge Hub
          </h1>
          <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-ion-1">
            Verified timestamped ledger, live line discrepancies, and curated slate cards. Start
            free or jump straight into member access.
          </p>
          <div className="mt-4 inline-flex flex-wrap items-center justify-center gap-2 text-xs text-ion-2">
            <span className="border border-mineral bg-eclipse px-3 py-1 font-numerals">
              {gate.checkoutEnabled
                ? "Active Slate Checkout Open"
                : "GSE Pro + Live Tools Open"}
            </span>
            <span className="border border-plasma/50 bg-plasma/10 px-3 py-1 font-numerals text-plasma">
              Code {ACTIVE_PRE_KICKOFF_PROMO_CODE} on Standard &amp; Pro
            </span>
          </div>
        </header>

        <section aria-label="Primary actions" className="mt-8 flex flex-col gap-3.5">
          <TrackedCheckoutLink
            href={freeRoomUrl}
            target="_blank"
            rel="noopener noreferrer"
            eventName="free_war_room_clicked"
            surface="links_bio_hub"
            packageSlug="free-war-room"
            plan="free"
            price={0}
            ctaLabel="links_free_whop_war_room"
            className="flex min-h-[56px] items-center justify-between gap-4 border border-plasma bg-plasma px-5 py-4 text-plasma-ink transition-colors hover:bg-plasma-glow"
          >
            <div>
              <p className="font-numerals text-[11px] font-bold uppercase tracking-[0.18em] text-plasma-ink">
                Start Here | $0
              </p>
              <p className="mt-0.5 text-base font-bold">Join the Free Whop War Room</p>
            </div>
            <span className="font-numerals text-xs font-bold uppercase tracking-[0.14em]">
              Open -&gt;
            </span>
          </TrackedCheckoutLink>

          <TrackedCheckoutLink
            href={proMonthlyCheckoutUrl}
            surface="links_bio_hub"
            packageSlug="season-membership"
            packageName="GSE Pro Founding Monthly"
            plan="founding-monthly"
            price={39}
            ctaLabel="links_pro_monthly_39"
            className="flex min-h-[56px] items-center justify-between gap-4 border border-plasma/80 bg-eclipse px-5 py-4 transition-colors hover:border-plasma"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-plasma">
                Direct 1-Click Access | $39/mo (Code {ACTIVE_PRE_KICKOFF_PROMO_CODE} 20% Off)
              </p>
              <p className="mt-0.5 text-base font-semibold text-ion-white">
                Unlock GSE Pro: Full +EV Scanner, NBA Props, {activeSlate.slateLabel} DFS &amp; Sunday Slate
              </p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-plasma">
              Join Pro -&gt;
            </span>
          </TrackedCheckoutLink>

          {gate.checkoutEnabled ? (
            <TrackedCheckoutLink
              href={sundayCreditBackCheckoutUrl}
              surface="links_bio_hub"
              packageSlug="sunday-full-slate-pack"
              packageName="Sunday Credit-Back Slate"
              plan="credit-back"
              price={39}
              ctaLabel="links_sunday_credit_back_39"
              className="flex min-h-[56px] items-center justify-between gap-4 border border-mineral bg-eclipse px-5 py-4 transition-colors hover:border-plasma"
            >
              <div>
                <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-ion-2">
                  Featured Single Slate | $39 Credit-Back
                </p>
                <p className="mt-0.5 text-base font-semibold text-ion-white">
                  Unlock Sunday Main Slate ($39 - 7-Day Free Replacement)
                </p>
              </div>
              <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-ion-white">
                Unlock -&gt;
              </span>
            </TrackedCheckoutLink>
          ) : (
            <TrackedCheckoutLink
              href={rosCheckoutUrl}
              surface="links_bio_hub"
              packageSlug="season-membership"
              packageName="GSE Pro Rest-of-Season All-Access"
              plan="rest-of-season"
              price={149}
              ctaLabel="links_rest_of_season_149"
              className="flex min-h-[56px] items-center justify-between gap-4 border border-mineral bg-eclipse px-5 py-4 transition-colors hover:border-plasma"
            >
              <div>
                <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-ion-2">
                  All-Access Season Pass | $149 One-Time
                </p>
                <p className="mt-0.5 text-base font-semibold text-ion-white">
                  Unlock Rest-of-Season All-Access (NFL + NBA + +EV Scanner + DFS)
                </p>
              </div>
              <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-ion-white">
                Unlock -&gt;
              </span>
            </TrackedCheckoutLink>
          )}

          <Link
            href={evUrl}
            className="flex min-h-[56px] items-center justify-between gap-4 border border-mineral bg-eclipse px-5 py-4 transition-colors hover:border-plasma"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-ion-2">
                Free Live Preview
              </p>
              <p className="mt-0.5 text-base font-semibold text-ion-white">
                Live +EV Line Scanner
              </p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-ion-1">
              Scan -&gt;
            </span>
          </Link>

          <Link
            href={packagesUrl}
            className="flex min-h-[56px] items-center justify-between gap-4 border border-plasma/60 bg-eclipse px-5 py-4 transition-colors hover:border-plasma"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-plasma">
                All Passes &amp; Plans
              </p>
              <p className="mt-0.5 text-base font-semibold text-ion-white">
                View Active Slate Packs &amp; Pro Membership
              </p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-plasma">
              Browse -&gt;
            </span>
          </Link>

          <Link
            href={recordUrl}
            className="flex min-h-[56px] items-center justify-between gap-4 border border-mineral bg-eclipse px-5 py-4 transition-colors hover:border-plasma"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-ion-2">
                Verified History
              </p>
              <p className="mt-0.5 text-base font-semibold text-ion-white">
                Public Timestamped Record &amp; Grading
              </p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-ion-1">
              Verify -&gt;
            </span>
          </Link>
        </section>

        <OfferEmailCaptureBar surface="links_bio_hub" className="mt-8" />

        <p className="mt-8 text-center text-xs leading-5 text-ion-2">
          Sports analytics and statistical research only. Not a sportsbook; no wagers accepted.
        </p>
      </main>
      <Footer />
    </div>
  );
}
