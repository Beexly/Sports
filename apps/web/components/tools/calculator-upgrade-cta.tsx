import { TrackedCtaLink } from "@/components/analytics/tracked-cta-link";
import { ACTIVE_PRE_KICKOFF_PROMO_CODE } from "@/lib/conversion/week12-primetime-config";

/**
 * Software & data upgrade CTA card for /tools pages.
 * Pure internal product routing (/ev, /packages, /pricing); zero performance
 * claims and zero outbound or affiliate links.
 */
export function CalculatorUpgradeCta({ className = "mt-8" }: { readonly className?: string }): JSX.Element {
  return (
    <section
      aria-label="Explore live market scanners and slate packs"
      className={`surface-card border border-plasma/30 p-5 ${className}`}
    >
      <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-plasma">
        Want live consensus scans and pre-kickoff cards?
      </p>
      <p className="mt-2 text-sm leading-6 text-ion-1">
        Apply promo code{" "}
        <code className="rounded bg-eclipse px-1.5 py-0.5 font-mono text-xs text-ion-white">
          {ACTIVE_PRE_KICKOFF_PROMO_CODE}
        </code>{" "}
        at checkout, open the free public price-gap scanner, or review all plans.
      </p>
      <div className="mt-4 flex flex-wrap gap-2.5">
        <TrackedCtaLink
          href="/packages"
          surface="calculator_upgrade_cta"
          ctaId="sunday_slate_packs"
          variant="primary"
          className="btn btn-primary min-h-11"
        >
          Sunday Slate &amp; Packs ({ACTIVE_PRE_KICKOFF_PROMO_CODE})
        </TrackedCtaLink>
        <TrackedCtaLink
          href="/ev"
          surface="calculator_upgrade_cta"
          ctaId="free_live_ev_scanner"
          variant="ghost"
          className="btn btn-ghost min-h-11"
        >
          Free Live /ev Scanner
        </TrackedCtaLink>
        <TrackedCtaLink
          href="/pricing"
          surface="calculator_upgrade_cta"
          ctaId="pricing_free_war_room"
          variant="ghost"
          className="btn btn-ghost min-h-11"
        >
          Pricing &amp; Free War Room
        </TrackedCtaLink>
      </div>
    </section>
  );
}
