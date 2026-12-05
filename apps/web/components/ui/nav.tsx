import React, { type ReactNode } from "react";
import { BrandLockup } from "@/components/brand/brand-lockup";
import { NavAuthFallback } from "@/components/ui/nav-auth";

/**
 * Field IA — one door per job. Board is THE board.
 *
 * The desktop bar mirrors components/ui/mobile-nav.tsx section for section.
 * Keep them in step: a door added or removed here is added or removed there
 * in the same change.
 */
export interface RevenuePillar {
  label: string;
  href: string;
  desc: string;
}

/**
 * The 5 Revenue Pillars of Galaxy Sports Edge.
 * Exact routes representing core commercial and tactical value streams.
 */
export const FIVE_REVENUE_PILLARS: readonly RevenuePillar[] = [
  { label: "Price Gaps", href: "/ev", desc: "Live PrizePicks and Underdog line gaps across NFL, NBA, NHL, and CFB" },
  { label: "Galaxy Picks", href: "/picks", desc: "Selective weekly picks with clear pass notes" },
  { label: "DraftKings DFS", href: "/fantasy/dfs", desc: "DraftKings cash and tournament lineups" },
  { label: "Record", href: "/record", desc: "Public settled record" },
  { label: "Pricing", href: "/pricing", desc: "Simple plans and weekend packs" },
];

export const COMMERCIAL_REVENUE_PILLARS = FIVE_REVENUE_PILLARS;

/**
 * NavChrome — the shared static shell of the global bar: brand lockup and
 * the top-bar doors on the left, the caller's right rail in the slot.
 */
function NavChrome({ right }: { readonly right: ReactNode }) {
  return (
    <header className="nav">
      <div className="container nav-inner">
        <div className="nav-left">
          <BrandLockup />

          <nav className="nav-links" aria-label="Primary">
            <a href="/ev">PRICE GAPS</a>
            <a href="/pricing">PLANS &amp; PACKS</a>
            <a href="/record">RECORD</a>
          </nav>
        </div>

        {right}
      </div>

      {/* This week's packs — quiet secondary bar; scrolls sideways on phones. */}
      <div
        className="nav-pillars-bar border-t border-mineral/70 bg-carbon"
        data-testid="five-revenue-pillars-bar"
      >
        <div className="container flex items-center gap-5">
          <nav
            className="flex min-w-0 flex-1 items-center gap-5 overflow-x-auto whitespace-nowrap py-0 text-[13px] font-semibold uppercase tracking-[0.06em] sm:gap-7"
            aria-label="This week’s packs"
          >
            {FIVE_REVENUE_PILLARS.map((pillar) => (
              <a
                key={pillar.href}
                href={pillar.href}
                title={pillar.desc}
                className="inline-flex min-h-[44px] shrink-0 items-center text-[13px] font-semibold text-ion-1 underline-offset-4 transition-colors hover:text-ion-white hover:underline focus-visible:text-ion-white focus-visible:underline"
              >
                {pillar.label}
              </a>
            ))}
          </nav>
          <a
            href="/fantasy/nba"
            title="NBA DraftKings DFS slate and player projections"
            className="hidden min-h-[44px] shrink-0 items-center gap-1.5 border-l border-mineral/70 pl-4 text-[13px] font-semibold uppercase tracking-[0.06em] text-amber-300 underline-offset-4 transition-colors hover:text-ion-white hover:underline focus-visible:text-ion-white focus-visible:underline sm:inline-flex"
          >
            <span aria-hidden="true" className="h-2 w-2 rounded-full bg-amber-400" />
            <span>NBA DFS</span>
          </a>
        </div>
      </div>
    </header>
  );
}

/**
 * Nav — the Galaxy Sports Edge global navigation bar.
 *
 * CORRECTION (next@14.2.35 without PPR): calling cookies()/auth() inside a
 * Suspense child still marks the parent route dynamic (ƒ) and forces a Lambda
 * per page. Rendering NavAuthFallback directly keeps all storefront and
 * marketing pages 100% static CDN routes with zero SSR cookie/session faults.
 */
export function Nav() {
  return <NavChrome right={<NavAuthFallback />} />;
}

/**
 * NavSkeleton — the same bar, painted with the anonymous right rail directly.
 */
export function NavSkeleton() {
  return <NavChrome right={<NavAuthFallback />} />;
}
