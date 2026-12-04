"use client";

import { useState } from "react";
import Link from "next/link";
import { TERMINAL_V2_TIERS, type TerminalV2Interval } from "@/lib/pricing/terminal-v2-tiers";

export function TerminalV2PricingView(): JSX.Element {
  const [interval, setInterval] = useState<TerminalV2Interval>("year");

  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
      <div className="text-center">
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#FF4D2E]">
          Galaxy Sports Edge Terminal V2
        </p>
        <h1 className="mt-3 font-display text-4xl uppercase tracking-tight text-white sm:text-5xl">
          Open Field to Full-Slate Precision
        </h1>
        <p className="mx-auto mt-3 max-w-2xl text-sm text-[#C4BFB6]">
          Start free on Open Field, or choose an Annual plan for 4+ months free across NFL, CFB, NBA, NHL, and MLS.
        </p>
        <div className="mt-6 inline-flex rounded-lg border border-[#252833] bg-[#0E1015] p-1">
          <button
            type="button"
            onClick={() => setInterval("year")}
            className={`rounded px-4 py-2 text-xs font-bold uppercase tracking-wider ${
              interval === "year" ? "bg-[#FF4D2E] text-white" : "text-[#C4BFB6]"
            }`}
          >
            Annual (Save up to $349/yr)
          </button>
          <button
            type="button"
            onClick={() => setInterval("month")}
            className={`rounded px-4 py-2 text-xs font-bold uppercase tracking-wider ${
              interval === "month" ? "bg-[#FF4D2E] text-white" : "text-[#C4BFB6]"
            }`}
          >
            Monthly
          </button>
        </div>
      </div>

      <div className="mt-10 grid gap-8 lg:grid-cols-3">
        {TERMINAL_V2_TIERS.map((tier) => {
          const price = interval === "year" ? tier.annualUsd : tier.monthlyUsd;
          const unit = tier.id === "OPEN_FIELD" ? "/ free" : interval === "year" ? "/ year" : "/ month";
          return (
            <div
              key={tier.id}
              className={`flex flex-col justify-between rounded-xl border p-7 ${
                tier.id === "GSE_ELITE"
                  ? "border-[#FF4D2E] bg-[#12141C]"
                  : "border-[#252833] bg-[#0E1015]"
              }`}
            >
              <div>
                <h2 className="font-display text-2xl uppercase tracking-wide text-white">{tier.name}</h2>
                <div className="mt-4 flex items-baseline">
                  <span className="font-display text-5xl text-white">${price}</span>
                  <span className="ml-2 text-xs uppercase tracking-wider text-[#8F8A82]">{unit}</span>
                </div>
                {interval === "year" && tier.annualSavingsUsd > 0 && (
                  <p className="mt-1 text-xs font-semibold text-[#FF4D2E]">
                    ${tier.effectiveMonthlyFromAnnualUsd.toFixed(2)}/mo effective - save ${tier.annualSavingsUsd}/yr
                  </p>
                )}
                <p className="mt-4 text-xs leading-relaxed text-[#C4BFB6]">{tier.tagline}</p>
                <ul className="mt-6 space-y-2.5 text-xs text-[#EDE8E0]">
                  {tier.features.map((f) => (
                    <li key={f} className="flex items-start gap-2">
                      <span className="font-bold text-[#FF4D2E]">✓</span>
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="mt-8">
                {tier.id === "OPEN_FIELD" ? (
                  <Link
                    href="/tools/sgp-hidden-vig-calculator"
                    className="inline-flex min-h-[46px] w-full items-center justify-center rounded border border-[#EDE8E0]/40 text-xs font-bold uppercase tracking-wider text-white hover:border-[#FF4D2E]"
                  >
                    Open Free SGP Hidden-Vig Tool →
                  </Link>
                ) : (
                  <Link
                    href={
                      tier.id === "GSE_PRO"
                        ? "/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                        : "/api/packages/checkout?packageSlug=season-membership&plan=standard-monthly"
                    }
                    className="inline-flex min-h-[46px] w-full items-center justify-center rounded bg-[#FF4D2E] text-xs font-bold uppercase tracking-wider text-white hover:bg-[#e03e20]"
                  >
                    {`Start ${tier.name} ($${tier.monthlyUsd}/mo) →`}
                  </Link>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
