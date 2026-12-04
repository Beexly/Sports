import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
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
  const sundayCreditBackCheckoutUrl = buildUtmUrl(
    "/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true",
    { ...utmParams, content: "sunday_credit_back_39" },
  );

  return (
    <div className="relative min-h-screen bg-gse-obsidian text-gse-white">
      <Nav />
      <main id="main-content" className="mx-auto w-full max-w-2xl px-4 pb-20 pt-10 sm:px-6">
        <header className="border-b border-gse-border pb-7 text-center">
          <p className="font-numerals text-[11px] uppercase tracking-[0.22em] text-gse-cyan">
            {activeSlate.headerLabel}
          </p>
          <h1 className="mt-3 font-display text-3xl leading-tight text-gse-white sm:text-4xl">
            Galaxy Sports Edge Hub
          </h1>
          <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-ion-1">
            Verified timestamped ledger, live line discrepancies, and curated slate cards. Start
            free or jump straight into member access.
          </p>
          <div className="mt-4 inline-flex flex-wrap items-center justify-center gap-2 text-xs text-ion-2">
            <span className="border border-gse-border bg-gse-surface px-3 py-1 font-numerals">
              {gate.checkoutEnabled
                ? "Active Slate Checkout Open"
                : "Discipline Gate: Open Free Tools"}
            </span>
            <span className="border border-gse-gold/40 bg-gse-gold/10 px-3 py-1 font-numerals text-gse-gold">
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
            className="flex min-h-[56px] items-center justify-between gap-4 border border-gse-cyan bg-gse-cyan/10 px-5 py-4 transition-colors hover:bg-gse-cyan hover:text-gse-obsidian"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-gse-cyan">
                Start Here | $0
              </p>
              <p className="mt-0.5 text-base font-semibold">Join the Free Whop War Room</p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em]">
              Open -&gt;
            </span>
          </TrackedCheckoutLink>

          <Link
            href={packagesUrl}
            className="flex min-h-[56px] items-center justify-between gap-4 border border-gse-gold/60 bg-gse-surface px-5 py-4 transition-colors hover:border-gse-gold"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-gse-gold">
                All Passes &amp; Plans
              </p>
              <p className="mt-0.5 text-base font-semibold text-gse-white">
                View Active Slate Packs &amp; Pro Membership
              </p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-gse-gold">
              Browse -&gt;
            </span>
          </Link>

          <TrackedCheckoutLink
            href={sundayCreditBackCheckoutUrl}
            surface="links_bio_hub"
            packageSlug="sunday-full-slate-pack"
            packageName="Sunday Credit-Back Slate"
            plan="credit-back"
            price={39}
            ctaLabel="links_sunday_credit_back_39"
            className="flex min-h-[56px] items-center justify-between gap-4 border border-gse-border bg-gse-surface px-5 py-4 transition-colors hover:border-gse-white"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-ion-2">
                Featured Single Slate | $39 Credit-Back
              </p>
              <p className="mt-0.5 text-base font-semibold text-gse-white">
                Unlock Sunday Main Slate ($39 Credits Toward Rest-of-Season)
              </p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-gse-white">
              Unlock -&gt;
            </span>
          </TrackedCheckoutLink>

          <Link
            href={evUrl}
            className="flex min-h-[56px] items-center justify-between gap-4 border border-gse-border bg-gse-surface px-5 py-4 transition-colors hover:border-gse-cyan"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-ion-2">
                Free Live Preview
              </p>
              <p className="mt-0.5 text-base font-semibold text-gse-white">
                Live +EV Line Scanner
              </p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-ion-1">
              Scan -&gt;
            </span>
          </Link>

          <Link
            href={recordUrl}
            className="flex min-h-[56px] items-center justify-between gap-4 border border-gse-border bg-gse-surface px-5 py-4 transition-colors hover:border-gse-white"
          >
            <div>
              <p className="font-numerals text-[11px] uppercase tracking-[0.18em] text-ion-2">
                Verified History
              </p>
              <p className="mt-0.5 text-base font-semibold text-gse-white">
                Public Timestamped Record &amp; Grading
              </p>
            </div>
            <span className="font-numerals text-xs font-semibold uppercase tracking-[0.14em] text-ion-1">
              Verify -&gt;
            </span>
          </Link>
        </section>

        <p className="mt-8 text-center text-xs leading-5 text-ion-2">
          Sports analytics and statistical research only. Not a sportsbook; no wagers accepted.
        </p>
      </main>
      <Footer />
    </div>
  );
}
