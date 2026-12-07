import React, { type ReactNode } from "react";
import { BrandLockup } from "@/components/brand/brand-lockup";
import { NavAuthFallback } from "@/components/ui/nav-auth";
import { NavAuthClient } from "@/components/ui/nav-auth-client";

/**
 * Field IA — one concise top bar, one door per job.
 *
 * The desktop bar mirrors components/ui/mobile-nav.tsx cleanly:
 * Price Gaps (/ev), Picks (/picks), DFS (/fantasy/dfs), Weather (/weather),
 * Record (/record), Pricing (/pricing).
 */
export interface RevenuePillar {
  label: string;
  href: string;
  desc: string;
}

/**
 * Six unified public navigation doors (no duplicate stacked nav rows).
 */
export const FIVE_REVENUE_PILLARS: readonly RevenuePillar[] = [
  { label: "Price Gaps", href: "/ev", desc: "Live PrizePicks and Underdog line gaps across NFL, NBA, NHL, and CFB" },
  { label: "Picks", href: "/picks", desc: "Selective weekly picks with clear pass notes" },
  { label: "DFS", href: "/fantasy/dfs", desc: "DraftKings cash and tournament lineups" },
  { label: "Weather", href: "/weather", desc: "Live NFL stadium wind, rain, and dome conditions" },
  { label: "Record", href: "/record", desc: "Public settled record" },
  { label: "Pricing", href: "/pricing", desc: "Simple plans and weekend packs" },
];

export const CORE_NAV_DOORS = FIVE_REVENUE_PILLARS;
export const COMMERCIAL_REVENUE_PILLARS = FIVE_REVENUE_PILLARS;

/**
 * NavChrome — the shared static shell of the global bar: brand lockup and
 * six unified top-bar doors on the left, auth/founder rail on the right.
 */
function NavChrome({ right }: { readonly right: ReactNode }) {
  return (
    <header className="nav">
      <div className="container nav-inner">
        <div className="nav-left">
          <BrandLockup />

          <nav className="nav-links" aria-label="Primary">
            {CORE_NAV_DOORS.map((door) => (
              <a key={door.href} href={door.href} title={door.desc}>
                {door.label.toUpperCase()}
              </a>
            ))}
          </nav>
        </div>

        {right}
      </div>
    </header>
  );
}

/**
 * Nav — the Galaxy Sports Edge global navigation bar.
 *
 * CORRECTION (next@14.2.35 without PPR): calling cookies()/auth() inside Nav or
 * a Suspense child marks the parent route dynamic. Keeping server auth() out
 * of Nav preserves static CDN routes while <NavAuthClient /> hydrates signed-in
 * founder / member state cleanly on the client via /api/auth/whoami.
 */
export function Nav() {
  return <NavChrome right={<NavAuthClient />} />;
}

/**
 * NavSkeleton — the same bar, painted with the anonymous right rail directly.
 */
export function NavSkeleton() {
  return <NavChrome right={<NavAuthFallback />} />;
}
