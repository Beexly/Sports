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
  surface: "home" | "pricing" | "packages" | "ev";
}

/**
 * Above-the-Fold 3-Second Mobile (390x844) & Desktop (1440x900) Fast Conversion Bar
 * - Zero scroll-jacking, zero horizontal overflow (w-full max-w-full), >=44px min-h-[48px] tap targets
 * - Two unmistakable primary doors (Sunday Credit-Back Pack + $0 Free Whop War Room) with PostHog CTA tracking
 * - Strictly complies with GSE Public Copy & Compliance Fence & GSE brand tokens
 */
export function TonightPrimetimeFastDoors({ surface }: TonightPrimetimeFastDoorsProps): JSX.Element {
  const activeSlate = getActiveSlateMeta();
  return (
    <section
      id="tonight-whop-fast-doors"
      data-testid={`tonight-kickoff-urgent-bar-${surface}`}
      aria-label="Featured Sunday Slate and Rest-of-Season Access"
      className="w-full max-w-full overflow-hidden rounded-2xl border border-gse-gold/45 bg-gse-obsidian p-4 text-gse-white shadow-2xl sm:p-5"
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center rounded-full bg-gse-gold/20 px-2.5 py-1 text-xs font-semibold text-gse-gold">
            {activeSlate.slateLabel.toUpperCase()} · CODE {ACTIVE_PRE_KICKOFF_PROMO_CODE} ($31.20)
          </span>
          <span className="text-xs font-semibold tracking-wide text-gse-cyan sm:text-sm">
            {activeSlate.matchupsSummary}
          </span>
        </div>
        <TrackedCheckoutLink
          href="/record"
          eventName="record_link_clicked"
          surface={`fast_doors_${surface}`}
          ctaLabel="inspect_public_record"
          className="inline-flex min-h-[36px] items-center text-xs font-medium text-slate-300 underline decoration-slate-600 underline-offset-4 hover:text-gse-white"
        >
          Inspect public graded ledger on /record -&gt;
        </TrackedCheckoutLink>
      </div>

      <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
        Unlock the sealed <strong className="text-gse-white">$39 Credit-Back Sunday Slate</strong> for{" "}
        <strong className="text-gse-gold">$31.20</strong> with code{" "}
        <code className="rounded bg-gse-surface px-1.5 py-0.5 font-mono text-gse-gold">
          {ACTIVE_PRE_KICKOFF_PROMO_CODE}
        </code>{" "}
        (full credit applies toward{" "}
        <strong className="text-gse-cyan">$149 Rest-of-Season + Playoffs</strong>), or jump into our{" "}
        <strong className="text-gse-white">$0 Free Whop War Room</strong> for live drops and public receipts.
      </p>

      {/* Primary two-door action row: zero decision paralysis */}
      <div className="mt-3.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        <TrackedCheckoutLink
          href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
          data-whop-url={SUNDAY_CREDIT_BACK_WHOP_URL}
          surface={`fast_doors_${surface}`}
          packageSlug="sunday-full-slate-pack"
          plan="credit-back"
          ctaLabel="unlock_sunday_credit_back_39_sharp20"
          className="flex min-h-[52px] w-full items-center justify-between rounded-xl bg-gse-gold px-4 py-3 text-sm font-bold text-gse-obsidian transition hover:opacity-90"
        >
          <span>Unlock Sunday Credit-Back Slate</span>
          <span className="rounded-md bg-gse-obsidian/15 px-2.5 py-0.5 text-xs font-bold">
            $39 -&gt; $31.20 ({ACTIVE_PRE_KICKOFF_PROMO_CODE})
          </span>
        </TrackedCheckoutLink>

        <TrackedCheckoutLink
          href={FREE_WAR_ROOM_WHOP_URL}
          target="_blank"
          rel="noopener noreferrer"
          eventName="free_war_room_clicked"
          surface={`fast_doors_${surface}`}
          packageSlug="free-war-room"
          plan="free"
          ctaLabel="join_free_whop_war_room"
          className="flex min-h-[52px] w-full items-center justify-between rounded-xl border border-gse-cyan bg-gse-cyan/15 px-4 py-3 text-sm font-bold text-gse-cyan transition hover:bg-gse-cyan hover:text-gse-obsidian"
        >
          <span>Join Free Whop War Room</span>
          <span className="rounded-md bg-gse-obsidian/45 px-2.5 py-0.5 text-xs font-semibold text-gse-white">
            $0 Access -&gt;
          </span>
        </TrackedCheckoutLink>
      </div>

      {/* Compact secondary row: Season upgrade, Pro Founding, All Packs, Live /ev */}
      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-gse-border/60 pt-2.5 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <TrackedCheckoutLink
            href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
            data-whop-url={REST_OF_SEASON_WHOP_URL}
            surface={`fast_doors_${surface}`}
            packageSlug="season-membership"
            plan="rest-of-season"
            ctaLabel="rest_of_season_149"
            className="inline-flex min-h-[36px] items-center rounded-lg border border-gse-gold/50 bg-gse-gold/10 px-3 py-1.5 font-semibold text-gse-gold transition hover:bg-gse-gold/20"
          >
            Rest-of-Season + Playoffs · $149
          </TrackedCheckoutLink>
          <TrackedCheckoutLink
            href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
            surface={`fast_doors_${surface}`}
            packageSlug="season-membership"
            plan="founding-monthly"
            ctaLabel="pro_founding_39_mo"
            className="inline-flex min-h-[36px] items-center rounded-lg border border-gse-cyan/40 bg-gse-cyan/10 px-3 py-1.5 font-semibold text-gse-cyan transition hover:bg-gse-cyan/20"
          >
            Pro Founding All-Sports · $39/mo
          </TrackedCheckoutLink>
          {surface !== "packages" ? (
            <TrackedCheckoutLink
              href="/packages#sunday-full-slate-pack"
              eventName="packages_funnel_clicked"
              surface={`fast_doors_${surface}`}
              ctaLabel="compare_all_packs"
              className="inline-flex min-h-[36px] items-center rounded-lg border border-gse-border bg-gse-surface px-3 py-1.5 font-semibold text-gse-white transition hover:border-gse-cyan"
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
          className="inline-flex min-h-[36px] items-center font-semibold text-gse-cyan underline decoration-gse-cyan/50 underline-offset-4 hover:text-gse-white"
        >
          Open Free Live /ev Scanner -&gt;
        </TrackedCheckoutLink>
      </div>
    </section>
  );
}
