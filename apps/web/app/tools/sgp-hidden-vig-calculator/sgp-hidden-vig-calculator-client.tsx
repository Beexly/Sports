"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { computeFrechetHoeffdingSgp } from "@/lib/tools/sgp-frechet-hoeffding";
import { Footer } from "@/components/ui/footer";
import { RiskDisclosure } from "@/components/ui/risk-disclosure";

export function SgpHiddenVigCalculatorClient(): JSX.Element {
  const [leg1, setLeg1] = useState("-110");
  const [leg2, setLeg2] = useState("-110");
  const [leg3, setLeg3] = useState("");
  const [quotedSgp, setQuotedSgp] = useState("+450");
  const [corrPct, setCorrPct] = useState("15");

  const parsed = useMemo(() => {
    try {
      const legs = [leg1, leg2, leg3]
        .map((v) => v.trim())
        .filter((v) => v.length > 0)
        .map((v) => Number(v));
      const quoted = Number(quotedSgp.trim());
      const lambda = Number(corrPct) / 100;
      return {
        ok: true as const,
        res: computeFrechetHoeffdingSgp({
          legAmericanOdds: legs,
          quotedSgpAmericanOdds: quoted,
          correlationLambda: lambda,
        }),
      };
    } catch (err) {
      return {
        ok: false as const,
        error: err instanceof Error ? err.message : "Enter valid American odds (e.g. -110, +140).",
      };
    }
  }, [leg1, leg2, leg3, quotedSgp, corrPct]);

  return (
    <main id="main-content" className="min-h-screen w-full bg-[#08090C] px-4 py-14 text-[#EDE8E0] sm:px-6 lg:px-8">
      <div className="mx-auto max-w-4xl">
        <Link href="/tools" className="text-xs font-semibold uppercase tracking-wider text-[#FF4D2E] hover:underline">
          ← Back to Free Calculators
        </Link>
        <h1 className="mt-4 font-display text-3xl uppercase tracking-tight text-white sm:text-5xl">
          SGP Hidden-Vig &amp; Correlation Bounds Calculator
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[#C4BFB6]">
          Same-game parlays often hide 15% to 30% extra hold behind correlated leg pricing. Enter individual leg
          American odds and the book&apos;s quoted SGP price to compute classical Frechet-Hoeffding bounds and the
          effective hidden vig tax.
        </p>

        <div className="mt-8 grid gap-6 rounded-xl border border-[#252833] bg-[#0E1015] p-6 sm:grid-cols-2">
          <label className="block text-xs uppercase tracking-wider text-[#C4BFB6]">
            Leg 1 American Odds
            <input
              type="text"
              value={leg1}
              onChange={(e) => setLeg1(e.target.value)}
              className="mt-2 w-full rounded border border-[#2D3140] bg-[#08090C] px-3 py-2 text-sm text-white"
            />
          </label>
          <label className="block text-xs uppercase tracking-wider text-[#C4BFB6]">
            Leg 2 American Odds
            <input
              type="text"
              value={leg2}
              onChange={(e) => setLeg2(e.target.value)}
              className="mt-2 w-full rounded border border-[#2D3140] bg-[#08090C] px-3 py-2 text-sm text-white"
            />
          </label>
          <label className="block text-xs uppercase tracking-wider text-[#C4BFB6]">
            Leg 3 American Odds (optional)
            <input
              type="text"
              value={leg3}
              onChange={(e) => setLeg3(e.target.value)}
              placeholder="e.g. +125"
              className="mt-2 w-full rounded border border-[#2D3140] bg-[#08090C] px-3 py-2 text-sm text-white"
            />
          </label>
          <label className="block text-xs uppercase tracking-wider text-[#C4BFB6]">
            Quoted Book SGP Odds
            <input
              type="text"
              value={quotedSgp}
              onChange={(e) => setQuotedSgp(e.target.value)}
              className="mt-2 w-full rounded border border-[#2D3140] bg-[#08090C] px-3 py-2 text-sm text-white"
            />
          </label>
          <label className="block text-xs uppercase tracking-wider text-[#C4BFB6] sm:col-span-2">
            Estimated Leg Correlation ({corrPct}%)
            <input
              type="range"
              min={-50}
              max={60}
              step={1}
              value={corrPct}
              onChange={(e) => setCorrPct(e.target.value)}
              className="mt-2 w-full accent-[#FF4D2E]"
            />
          </label>
        </div>

        <div className="mt-6 rounded-xl border border-[#252833] bg-[#12141C] p-6">
          {parsed.ok ? (
            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <p className="text-[11px] uppercase tracking-wider text-[#8F8A82]">Independent Product</p>
                <p className="mt-1 font-mono text-xl text-white">
                  {(parsed.res.independentJointProb * 100).toFixed(2)}%
                </p>
              </div>
              <div>
                <p className="text-[11px] uppercase tracking-wider text-[#8F8A82]">Frechet-Hoeffding Range</p>
                <p className="mt-1 font-mono text-xl text-white">
                  {(parsed.res.frechetLowerBound * 100).toFixed(1)}% - {(parsed.res.frechetUpperBound * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-[11px] uppercase tracking-wider text-[#8F8A82]">Hidden Vig Tax</p>
                <p className="mt-1 font-mono text-xl text-[#FF4D2E]">
                  {parsed.res.hiddenVigTaxPct.toFixed(2)}%
                </p>
                <p className="mt-1 text-xs text-[#C4BFB6]">
                  Fair Price: {parsed.res.fairAmericanOdds > 0 ? `+${parsed.res.fairAmericanOdds}` : parsed.res.fairAmericanOdds}
                </p>
              </div>
            </div>
          ) : (
            <p className="text-sm text-[#FF4D2E]">{parsed.error}</p>
          )}
        </div>
        <RiskDisclosure variant="compact" className="mt-8" />
      </div>
      <Footer />
    </main>
  );
}
