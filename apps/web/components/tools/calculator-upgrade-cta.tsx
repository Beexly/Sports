import Link from "next/link";
import { ACTIVE_PRE_KICKOFF_PROMO_CODE } from "@/lib/conversion/week12-primetime-config";
import { isPackWindowOpen } from "@/lib/packages/current-slate-meta";

/**
 * Software & data upgrade CTA card for /tools pages.
 * Pure internal product routing (/ev, /packages, /pricing); zero performance
 * claims and zero outbound or affiliate links.
 */
export function CalculatorUpgradeCta({ className = "mt-8" }: { readonly className?: string }): JSX.Element {
  const blackFridayOpen = isPackWindowOpen("THANKSGIVING_SLATE");
  return (
    <section
      aria-label="Explore live market scanners and slate packs"
      className={`surface-card border border-orbital-cyan/30 p-5 ${className}`}
    >
      <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-orbital-cyan">
        Want live consensus scans &amp; pre-kickoff cards?
      </p>
      <p className="mt-2 text-sm leading-6 text-ion-1">
        Apply promo code{" "}
        <code className="rounded bg-eclipse px-1.5 py-0.5 font-mono text-xs text-ion-white">
          {ACTIVE_PRE_KICKOFF_PROMO_CODE}
        </code>{" "}
        at checkout, open the free public price-gap scanner, or review all plans.
      </p>
      <div className="mt-4 flex flex-wrap gap-2.5">
        {blackFridayOpen ? (
          <a
            href="/api/packages/checkout?packageSlug=thanksgiving-5game-pack"
            className="btn btn-primary min-h-11"
          >
            Black Friday DEN @ PIT - $14
          </a>
        ) : null}
        <Link href="/packages" className="btn btn-primary min-h-11">
          Sunday Slate &amp; Packs ({ACTIVE_PRE_KICKOFF_PROMO_CODE})
        </Link>
        <Link href="/ev" className="btn btn-ghost min-h-11">
          Free Live /ev Scanner
        </Link>
        <Link href="/pricing" className="btn btn-ghost min-h-11">
          Pricing &amp; Free War Room
        </Link>
      </div>
    </section>
  );
}
