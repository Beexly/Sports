import React from "react";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
import {
  FREE_WAR_ROOM_WHOP_URL,
  ACTIVE_PRE_KICKOFF_PROMO_CODE,
  SUNDAY_CREDIT_BACK_WHOP_URL,
  REST_OF_SEASON_WHOP_URL,
} from "../../lib/conversion/week12-primetime-config";
import { getActiveSlateMeta } from "../../lib/packages/current-slate-meta";

export interface TonightPrimetimeFastDoorsProps {
  surface: "home" | "pricing" | "packages" | "ev" | "promotions";
  /**
   * Stage-5 gate state from the server page. When false, the $39 Credit-Back
   * checkout door is replaced by the Go Pro door so no CTA loops back into a
   * closed checkout. Defaults to true so standalone renders keep prior behavior;
   * every server page passes the live gate value.
   */
  checkoutEnabled?: boolean;
}

/**
 * Above-the-Fold 3-Second Mobile (390x844) & Desktop (1440x900) Fast Conversion Bar
 * - Zero scroll-jacking, zero horizontal overflow (w-full max-w-full), >=44px min-h-[48px] tap targets
 * - Two unmistakable primary doors (Sunday Credit-Back Pack + $0 Free Whop War Room) with PostHog CTA tracking
 * - Strictly complies with GSE Public Copy & Compliance Fence & GSE brand tokens
 */
export function TonightPrimetimeFastDoors({
  surface,
  checkoutEnabled = true,
}: TonightPrimetimeFastDoorsProps): JSX.Element {
  const activeSlate = getActiveSlateMeta();
  return (
    <section
      id="tonight-whop-fast-doors"
      data-testid={`tonight-kickoff-urgent-bar-${surface}`}
      aria-label="Featured Sunday Slate and Rest-of-Season Access"
      className="w-full max-w-full overflow-hidden rounded-2xl border border-mineral-hi bg-eclipse p-4 text-ion-white shadow-2xl sm:p-5"
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center rounded-full border border-plasma/50 bg-plasma/15 px-2.5 py-1 text-xs font-semibold text-plasma">
            {activeSlate.slateLabel.toUpperCase()} - CODE {ACTIVE_PRE_KICKOFF_PROMO_CODE} ON FIRST PAYMENT
          </span>
          <span className="text-xs font-semibold tracking-wide text-ion-1 sm:text-sm">
            {activeSlate.matchupsSummary}
          </span>
        </div>
        <TrackedCheckoutLink
          href="/record"
          eventName="record_link_clicked"
          surface={`fast_doors_${surface}`}
          ctaLabel="inspect_public_record"
          className="inline-flex min-h-[36px] items-center text-xs font-medium text-ion-1 underline decoration-mineral underline-offset-4 hover:text-ion-white"
        >
          Inspect public graded ledger on /record -&gt;
        </TrackedCheckoutLink>
      </div>

      <p className="mt-2 text-xs leading-relaxed text-ion-1 sm:text-sm">
        {checkoutEnabled ? (
          <>
            Unlock the <strong className="text-ion-white">$39 Credit-Back Sunday Slate</strong> (if it
            finishes even or down, you get a free same-tier replacement pack valid for 7 days, use it or
            lose it; does not apply toward{" "}
            <strong className="text-ion-white">$149 Rest-of-Season</strong>), use code{" "}
          </>
        ) : (
          <>
            The <strong className="text-ion-white">$39 Credit-Back Sunday Slate</strong> opens when a
            play clears the five-stage check (if it finishes even or down, you get a free same-tier
            replacement pack valid for 7 days, use it or lose it; does not apply toward{" "}
            <strong className="text-ion-white">$149 Rest-of-Season</strong>). Until then, use code{" "}
          </>
        )}
        <code className="rounded border border-mineral bg-carbon px-1.5 py-0.5 font-mono text-plasma">
          {ACTIVE_PRE_KICKOFF_PROMO_CODE}
        </code>{" "}
        on <strong className="text-plasma">$39/mo Pro Founding</strong>, or start in our{" "}
        <strong className="text-ion-white">$0 Free Whop War Room</strong> for live drops and public receipts.
      </p>

      {/* Primary two-door action row: zero decision paralysis. When the Stage-5
          gate is closed, the Credit-Back door becomes Go Pro so nothing links
          into a closed checkout. */}
      <div className="mt-3.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        {checkoutEnabled ? (
          <TrackedCheckoutLink
            href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
            data-whop-url={SUNDAY_CREDIT_BACK_WHOP_URL}
            surface={`fast_doors_${surface}`}
            packageSlug="sunday-full-slate-pack"
            plan="credit-back"
            ctaLabel="unlock_sunday_credit_back_39"
            className="flex min-h-[52px] w-full items-center justify-between rounded-xl bg-plasma px-4 py-3 text-sm font-bold text-plasma-ink transition hover:bg-plasma-glow"
          >
            <span>Unlock Sunday Credit-Back Slate</span>
            <span className="rounded-md bg-carbon/20 px-2.5 py-0.5 text-xs font-bold">
              $39 - 7-Day Free Replacement
            </span>
          </TrackedCheckoutLink>
        ) : (
          <TrackedCheckoutLink
            href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
            surface={`fast_doors_${surface}`}
            packageSlug="season-membership"
            plan="founding-monthly"
            ctaLabel="pro_founding_39_mo_primary"
            className="flex min-h-[52px] w-full items-center justify-between rounded-xl bg-plasma px-4 py-3 text-sm font-bold text-plasma-ink transition hover:bg-plasma-glow"
          >
            <span>Go Pro - Pro Founding</span>
            <span className="rounded-md bg-carbon/20 px-2.5 py-0.5 text-xs font-bold">
              $39/mo - Live Now
            </span>
          </TrackedCheckoutLink>
        )}

        <TrackedCheckoutLink
          href={FREE_WAR_ROOM_WHOP_URL}
          target="_blank"
          rel="noopener noreferrer"
          eventName="free_war_room_clicked"
          surface={`fast_doors_${surface}`}
          packageSlug="free-war-room"
          plan="free"
          ctaLabel="join_free_whop_war_room"
          className="flex min-h-[52px] w-full items-center justify-between rounded-xl border border-mineral-hi bg-carbon px-4 py-3 text-sm font-bold text-ion-white transition hover:border-plasma"
        >
          <span>Join Free Whop War Room</span>
          <span className="rounded-md border border-mineral bg-eclipse px-2.5 py-0.5 text-xs font-semibold text-ion-1">
            $0 Access -&gt;
          </span>
        </TrackedCheckoutLink>
      </div>

      {/* Compact secondary row: Season upgrade, Pro Founding, All Packs, Live /ev */}
      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-mineral pt-2.5 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <TrackedCheckoutLink
            href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
            data-whop-url={REST_OF_SEASON_WHOP_URL}
            surface={`fast_doors_${surface}`}
            packageSlug="season-membership"
            plan="rest-of-season"
            ctaLabel="rest_of_season_149"
            className="inline-flex min-h-[36px] items-center rounded-lg border border-plasma/50 bg-plasma/10 px-3 py-1.5 font-semibold text-plasma transition hover:bg-plasma/20"
          >
            Rest-of-Season + Playoffs - $149
          </TrackedCheckoutLink>
          <TrackedCheckoutLink
            href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
            surface={`fast_doors_${surface}`}
            packageSlug="season-membership"
            plan="founding-monthly"
            ctaLabel="pro_founding_39_mo"
            className="inline-flex min-h-[36px] items-center rounded-lg border border-mineral-hi bg-carbon px-3 py-1.5 font-semibold text-ion-white transition hover:border-plasma"
          >
            Pro Founding All-Sports - $39/mo
          </TrackedCheckoutLink>
          {surface !== "packages" ? (
            <TrackedCheckoutLink
              href="/packages#sunday-full-slate-pack"
              eventName="packages_funnel_clicked"
              surface={`fast_doors_${surface}`}
              ctaLabel="compare_all_packs"
              className="inline-flex min-h-[36px] items-center rounded-lg border border-mineral bg-carbon px-3 py-1.5 font-semibold text-ion-1 transition hover:border-plasma hover:text-ion-white"
            >
              Compare All Slate Packs -&gt;
            </TrackedCheckoutLink>
          ) : null}
        </div>
        <TrackedCheckoutLink
          href="/ev"
          eventName="ev_scanner_clicked"
          surface={`fast_doors_${surface}`}
          ctaLabel="open_live_ev_scanner"
          className="inline-flex min-h-[36px] items-center font-semibold text-plasma underline decoration-plasma/50 underline-offset-4 hover:text-ion-white"
        >
          Open Free Live /ev Scanner -&gt;
        </TrackedCheckoutLink>
      </div>
    </section>
  );
}
