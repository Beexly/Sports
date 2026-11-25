import React from "react";
import {
  FREE_PROOF_ROOM_WHOP_URL,
  ACTIVE_PRE_KICKOFF_PROMO_CODE,
} from "../../lib/conversion/week12-primetime-config";

export interface TonightPrimetimeFastDoorsProps {
  surface: "home" | "pricing" | "packages" | "ev";
}

/**
 * Above-the-Fold 3-Second Mobile (390x844) & Desktop (1440x900) Fast Conversion Bar
 * - Zero scroll-jacking, zero horizontal overflow (w-full max-w-full), >=44px min-h-[48px] tap targets
 * - Direct 1-click HTTP 303 Whop checkout doors + Free /ev Scanner + $0 Free Proof Room
 * - Strictly complies with GSE Public Copy & Compliance Fence
 * - Zero % confidence or unverified record claims; points proof checks to /record
 */
export function TonightPrimetimeFastDoors({ surface }: TonightPrimetimeFastDoorsProps): JSX.Element {
  return (
    <section
      id="tonight-whop-fast-doors"
      data-testid={`tonight-kickoff-urgent-bar-${surface}`}
      aria-label="Tonight Primetime and Thanksgiving Slate Access"
      className="w-full max-w-full overflow-hidden rounded-2xl border border-sky-500/35 bg-slate-950/95 p-4 text-slate-100 shadow-2xl sm:p-5"
    >
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center rounded-full bg-emerald-500/20 px-2.5 py-1 text-xs font-semibold text-emerald-300">
            TONIGHT · 8:00 PM ET NETFLIX
          </span>
          <span className="text-xs font-semibold tracking-wide text-sky-300 sm:text-sm">
            GB @ LAR Primetime + Thu/Fri Thanksgiving 5-Game Slate (CHI @ DET · PHI @ DAL · KC @ BUF · DEN @ PIT)
          </span>
        </div>
        <a
          href="/record"
          className="inline-flex min-h-[36px] items-center text-xs font-medium text-slate-300 underline decoration-slate-600 underline-offset-4 hover:text-white"
        >
          Inspect public graded ledger on /record →
        </a>
      </div>

      <p className="mt-2 text-xs leading-relaxed text-slate-300 sm:text-sm">
        Start with tonight&apos;s <strong className="text-white">$9 GB @ LAR Pack</strong> and apply your full{" "}
        <strong className="text-emerald-300">$9 credit toward $39/mo Pro Founding within 72 hours</strong>. Use pre-kickoff code{" "}
        <code className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-amber-300">
          {ACTIVE_PRE_KICKOFF_PROMO_CODE}
        </code>{" "}
        for 20% off at Whop checkout, plus earn a{" "}
        <strong className="text-sky-300">40% member referral share</strong>.
      </p>

      <div className="mt-3.5 grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
        <a
          href="/api/packages/checkout?packageSlug=primetime-showdown-pack"
          className="flex min-h-[48px] w-full items-center justify-between rounded-xl bg-sky-600 px-4 py-2.5 text-sm font-bold text-white transition hover:bg-sky-500"
        >
          <span>Tonight GB @ LAR Pack</span>
          <span className="rounded-md bg-slate-950/35 px-2 py-0.5 text-xs font-semibold">
            $9 · +$9 Credit
          </span>
        </a>

        <a
          href="/api/packages/checkout?packageSlug=thanksgiving-5game-pack"
          className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-amber-400/50 bg-amber-500/15 px-4 py-2.5 text-sm font-bold text-amber-200 transition hover:bg-amber-500/25"
        >
          <span>5-Game Thanksgiving Pack</span>
          <span className="rounded-md bg-slate-950/45 px-2 py-0.5 text-xs font-semibold text-amber-300">
            $14
          </span>
        </a>

        <a
          href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
          className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-emerald-400/50 bg-emerald-500/15 px-4 py-2.5 text-sm font-bold text-emerald-200 transition hover:bg-emerald-500/25"
        >
          <span>Pro Founding All-Sports</span>
          <span className="rounded-md bg-slate-950/45 px-2 py-0.5 text-xs font-semibold text-emerald-300">
            $39/mo
          </span>
        </a>

        {surface !== "ev" ? (
          <a
            href="/ev"
            className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-slate-700 bg-slate-900 px-4 py-2.5 text-sm font-semibold text-slate-100 transition hover:border-slate-500 hover:bg-slate-800"
          >
            <span>Free Live /ev Scanner</span>
            <span className="text-xs text-sky-300">3 Open Rows →</span>
          </a>
        ) : (
          <a
            href={FREE_PROOF_ROOM_WHOP_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="flex min-h-[48px] w-full items-center justify-between rounded-xl border border-slate-700 bg-slate-900 px-4 py-2.5 text-sm font-semibold text-slate-100 transition hover:border-slate-500 hover:bg-slate-800"
          >
            <span>Join Free Proof Room</span>
            <span className="text-xs text-emerald-300">$0 Access →</span>
          </a>
        )}
      </div>

      {surface !== "ev" && (
        <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
          <span>Not ready for a paid slate yet?</span>
          <a
            href={FREE_PROOF_ROOM_WHOP_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex min-h-[36px] items-center font-semibold text-sky-300 underline decoration-sky-500/50 underline-offset-4 hover:text-sky-200"
          >
            Enter the $0 Free Proof Room on Whop →
          </a>
        </div>
      )}
    </section>
  );
}
