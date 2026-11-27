import React from "react";
import {
  FREE_WAR_ROOM_WHOP_URL,
  ACTIVE_PRE_KICKOFF_PROMO_CODE,
  SUNDAY_CREDIT_BACK_WHOP_URL,
  REST_OF_SEASON_WHOP_URL,
} from "../../lib/conversion/week12-primetime-config";
import { getActiveSlateMeta, isPackWindowOpen } from "../../lib/packages/current-slate-meta";

export interface TonightPrimetimeFastDoorsProps {
  surface: "home" | "pricing" | "packages" | "ev";
}

/**
 * Above-the-Fold 3-Second Mobile (390x844) & Desktop (1440x900) Fast Conversion Bar
 * - Zero scroll-jacking, zero horizontal overflow (w-full max-w-full), >=44px min-h-[48px] tap targets
 * - Direct 1-click HTTP 303 Whop checkout doors + Free /ev Scanner + $0 Free Whop War Room
 * - Strictly complies with GSE Public Copy & Compliance Fence & GSE brand tokens
 */
export function TonightPrimetimeFastDoors({ surface }: TonightPrimetimeFastDoorsProps): JSX.Element {
  const activeSlate = getActiveSlateMeta();
  const blackFridayOpen = isPackWindowOpen("THANKSGIVING_SLATE");
  return (
    <section
      id="tonight-whop-fast-doors"
      data-testid={`tonight-kickoff-urgent-bar-${surface}`}
      aria-label="Featured Sunday Slate and Rest-of-Season Access"
      className="w-full max-w-full overflow-hidden rounded-2xl border border-gse-cyan/35 bg-gse-obsidian p-4 text-gse-white shadow-2xl sm:p-5"
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center rounded-full bg-gse-gold/20 px-2.5 py-1 text-xs font-semibold text-gse-gold">
            {activeSlate.slateLabel.toUpperCase()} · CODE {ACTIVE_PRE_KICKOFF_PROMO_CODE}
          </span>
          <span className="text-xs font-semibold tracking-wide text-gse-cyan sm:text-sm">
            {activeSlate.matchupsSummary}
          </span>
        </div>
        <a
          href="/record"
          className="inline-flex min-h-[36px] items-center text-xs font-medium text-slate-300 underline decoration-slate-600 underline-offset-4 hover:text-gse-white"
        >
          Inspect public graded ledger on /record →
        </a>
      </div>

      <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
        Unlock the <strong className="text-gse-white">$39 Credit-Back Sunday Slate</strong> with code{" "}
        <code className="rounded bg-gse-surface px-1.5 py-0.5 font-mono text-gse-gold">
          {ACTIVE_PRE_KICKOFF_PROMO_CODE}
        </code>{" "}
        for 20% off, apply full credit toward{" "}
        <strong className="text-gse-cyan">$149 Rest-of-Season + Playoffs</strong>, or enter our Free Whop War Room.
      </p>

      <div
        className={`mt-3.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2 ${
          blackFridayOpen ? "lg:grid-cols-5" : "lg:grid-cols-4"
        }`}
      >
        {blackFridayOpen ? (
          <a
            href="/api/packages/checkout?packageSlug=thanksgiving-5game-pack"
            className="flex min-h-[48px] w-full items-center justify-between rounded-xl bg-gse-gold px-4 py-2.5 text-sm font-bold text-gse-obsidian transition hover:opacity-90"
          >
            <span>Black Friday DEN @ PIT</span>
            <span className="rounded-md bg-gse-obsidian/20 px-2 py-0.5 text-xs font-semibold">
              $14
            </span>
          </a>
        ) : null}
        <a
          href="/api/packages/checkout?packageSlug=sunday-full-slate-pack&creditBack=true"
          data-whop-url={SUNDAY_CREDIT_BACK_WHOP_URL}
          className="flex min-h-[48px] w-full items-center justify-between rounded-xl bg-gse-cyan px-4 py-2.5 text-sm font-bold text-gse-obsidian transition hover:opacity-90"
        >
          <span>Credit-Back Sunday Slate</span>
          <span className="rounded-md bg-gse-obsidian/20 px-2 py-0.5 text-xs font-semibold">
            $39 · {ACTIVE_PRE_KICKOFF_PROMO_CODE}
          </span>
        </a>

        <a
          href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
          data-whop-url={REST_OF_SEASON_WHOP_URL}
          className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-gse-gold/60 bg-gse-gold/15 px-4 py-2.5 text-sm font-bold text-gse-gold transition hover:bg-gse-gold/25"
        >
          <span>Rest-of-Season + Playoffs</span>
          <span className="rounded-md bg-gse-obsidian/45 px-2 py-0.5 text-xs font-semibold text-gse-gold">
            $149 Upgrade
          </span>
        </a>

        <a
          href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
          className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-gse-cyan/50 bg-gse-cyan/10 px-4 py-2.5 text-sm font-bold text-gse-cyan transition hover:bg-gse-cyan/20"
        >
          <span>Pro Founding All-Sports</span>
          <span className="rounded-md bg-gse-obsidian/45 px-2 py-0.5 text-xs font-semibold text-gse-cyan">
            $39/mo
          </span>
        </a>

        {surface !== "ev" ? (
          <a
            href={FREE_WAR_ROOM_WHOP_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-gse-border bg-gse-surface px-4 py-2.5 text-sm font-semibold text-gse-white transition hover:border-gse-cyan"
          >
            <span>Free Whop War Room</span>
            <span className="text-xs text-gse-cyan">$0 Access →</span>
          </a>
        ) : (
          <a
            href="/ev"
            className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-gse-border bg-gse-surface px-4 py-2.5 text-sm font-semibold text-gse-white transition hover:border-gse-cyan"
          >
            <span>Free Live /ev Scanner</span>
            <span className="text-xs text-gse-cyan">Open Preview Edges →</span>
          </a>
        )}
      </div>

      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
        <span>Inspect every graded release and pass free on /record.</span>
        <a
          href="/ev"
          className="inline-flex min-h-[36px] items-center font-semibold text-gse-cyan underline decoration-gse-cyan/50 underline-offset-4 hover:text-gse-white"
        >
          Open Live /ev Multi-Sport Scanner →
        </a>
      </div>
    </section>
  );
}
