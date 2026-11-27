"use client";

import { useMemo, useState } from "react";
import Link from "next/link";

function normCdf(z: number): number {
  const t = 1 / (1 + 0.2316419 * Math.abs(z));
  const d = 0.3989423 * Math.exp((-z * z) / 2);
  const prob = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
  return z >= 0 ? 1 - prob : prob;
}

/** Peter Acklam rational inverse standard normal CDF approximation. */
function normInv(p: number): number {
  const clamped = Math.min(1 - 1e-9, Math.max(1e-9, p));
  const a = [
    -3.969683028665376e1,
    2.209460984245205e2,
    -2.759285104469687e2,
    1.38357751867269e2,
    -3.066479806614716e1,
    2.506628277459239,
  ] as const;
  const b = [
    -5.447609879822406e1,
    1.615858368580409e2,
    -1.556989798598866e2,
    6.680131188771972e1,
    -1.328068155288572e1,
  ] as const;
  const c = [
    -7.784894002430293e-3,
    -3.223964580411365e-1,
    -2.400758277161838,
    -2.549732539343734,
    4.374664141464968,
    2.938163982698783,
  ] as const;
  const d = [
    7.784695709041462e-3,
    3.224671290700398e-1,
    2.445134137142996,
    3.754408661907416,
  ] as const;
  const pLow = 0.02425;
  const pHigh = 1 - pLow;

  if (clamped < pLow) {
    const q = Math.sqrt(-2 * Math.log(clamped));
    return (
      (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
      ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    );
  }
  if (clamped <= pHigh) {
    const q = clamped - 0.5;
    const r = q * q;
    return (
      ((((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q) /
      (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)
    );
  }
  const q = Math.sqrt(-2 * Math.log(1 - clamped));
  return -(
    (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
    ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
  );
}

export interface CopulaJointAnalysis {
  readonly pInd: number;
  readonly fhLow: number;
  readonly fhHigh: number;
  readonly pCopula: number;
  readonly pricingGap: number;
}

/**
 * Computes independent product, Frechet-Hoeffding bounds, and 32-step
 * midpoint-quadrature bivariate Gaussian copula joint exceedance probability.
 */
export function evaluateCopulaBounds(p1: number, p2: number, rho: number): CopulaJointAnalysis {
  const pInd = p1 * p2;
  const fhLow = Math.max(0, p1 + p2 - 1);
  const fhHigh = Math.min(p1, p2);
  const safeRho = Math.max(-0.98, Math.min(0.98, rho));
  const z1 = normInv(p1);
  const z2 = normInv(p2);

  if (Math.abs(safeRho) < 1e-6) {
    return { pInd, fhLow, fhHigh, pCopula: pInd, pricingGap: 0 };
  }

  const xMin = -6.5;
  const steps = 32;
  const dx = (z1 - xMin) / steps;
  const invSqrtOneMinusRho2 = 1 / Math.sqrt(1 - safeRho * safeRho);
  const invSqrt2Pi = 0.3989422804014327;
  let integral = 0;

  for (let i = 0; i < steps; i += 1) {
    const x = xMin + (i + 0.5) * dx;
    const phiX = invSqrt2Pi * Math.exp(-0.5 * x * x);
    const cond = normCdf((z2 - safeRho * x) * invSqrtOneMinusRho2);
    integral += phiX * cond * dx;
  }

  const pCopula = Math.min(fhHigh, Math.max(fhLow, integral));
  return {
    pInd,
    fhLow,
    fhHigh,
    pCopula,
    pricingGap: pCopula - pInd,
  };
}

export function CopulaCodexLab(): JSX.Element {
  const [p1, setP1] = useState<number>(0.55);
  const [p2, setP2] = useState<number>(0.54);
  const [rho, setRho] = useState<number>(0.48);

  const analysis = useMemo(() => evaluateCopulaBounds(p1, p2, rho), [p1, p2, rho]);

  const novaComment = useMemo(() => {
    if (rho >= 0.3) {
      return `Nova: Positive stack link rho=${rho.toFixed(2)} lifts joint hit probability from naive ${(analysis.pInd * 100).toFixed(2)} to ${(analysis.pCopula * 100).toFixed(2)} within Frechet-Hoeffding bounds [${(analysis.fhLow * 100).toFixed(1)}, ${(analysis.fhHigh * 100).toFixed(1)}]. Multiplying independent legs underprices correlated stacks.`;
    }
    if (rho <= -0.1) {
      return `Nova: Negative correlation rho=${rho.toFixed(2)} drags joint probability down to ${(analysis.pCopula * 100).toFixed(2)} (${(analysis.pricingGap * 100).toFixed(2)} gap below independence).`;
    }
    return "Nova: Drag p1, p2, and same-team correlation rho to watch the Gaussian copula trace the exact Frechet-Hoeffding feasibility envelope.";
  }, [analysis, rho]);

  const pctPos = (v: number): number => Math.min(98, Math.max(2, v * 100));

  return (
    <div className="surface-card border border-mineral p-6 sm:p-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#FF4D2E]">
            GSE Math Codex - Episode 05 - Frechet-Hoeffding &amp; Gaussian Copula
          </p>
          <h2 className="mt-2 font-display text-3xl uppercase tracking-tight text-white">
            Parlay Correlation &amp; Joint Probability Bounds
          </h2>
        </div>
        <span className="rounded border border-mineral bg-obsidian px-3 py-1.5 font-mono text-xs text-ion-1">
          Envelope [{analysis.fhLow.toFixed(4)}, {analysis.fhHigh.toFixed(4)}]
        </span>
      </div>

      <div className="grid gap-5 md:grid-cols-3">
        <div>
          <label htmlFor="cop-p1" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Leg 1 Marginal Prob (QB Pass Yds)</span>
            <strong className="text-white">{p1.toFixed(2)}</strong>
          </label>
          <input
            id="cop-p1"
            type="range"
            min={0.3}
            max={0.75}
            step={0.01}
            value={p1}
            onChange={(e) => setP1(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
        <div>
          <label htmlFor="cop-p2" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Leg 2 Marginal Prob (WR1 Rec Yds)</span>
            <strong className="text-white">{p2.toFixed(2)}</strong>
          </label>
          <input
            id="cop-p2"
            type="range"
            min={0.3}
            max={0.75}
            step={0.01}
            value={p2}
            onChange={(e) => setP2(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
        <div>
          <label htmlFor="cop-rho" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Correlation rho</span>
            <strong className="text-white">{rho >= 0 ? `+${rho.toFixed(2)}` : rho.toFixed(2)}</strong>
          </label>
          <input
            id="cop-rho"
            type="range"
            min={-0.3}
            max={0.7}
            step={0.02}
            value={rho}
            onChange={(e) => setRho(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-ion-2">Naive Independent (p1 x p2)</div>
          <div className="mt-1 font-display text-3xl text-ion-1">{analysis.pInd.toFixed(4)}</div>
        </div>
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-verify">Copula Joint Prob</div>
          <div className="mt-1 font-display text-3xl text-verify">{analysis.pCopula.toFixed(4)}</div>
        </div>
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-ion-2">Pricing Lift vs Naive</div>
          <div className={`mt-1 font-display text-3xl ${analysis.pricingGap >= 0 ? "text-verify" : "text-[#FF4D2E]"}`}>
            {analysis.pricingGap >= 0 ? `+${analysis.pricingGap.toFixed(4)}` : analysis.pricingGap.toFixed(4)}
          </div>
        </div>
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-ion-2">Frechet Upper Cap</div>
          <div className="mt-1 font-display text-3xl text-white">{analysis.fhHigh.toFixed(4)}</div>
        </div>
      </div>

      <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
        <div className="mb-2 flex justify-between font-mono text-xs text-ion-2">
          <span>Frechet Lower: {analysis.fhLow.toFixed(3)}</span>
          <span>Independent: {analysis.pInd.toFixed(3)} | Copula: {analysis.pCopula.toFixed(3)}</span>
          <span>Frechet Upper: {analysis.fhHigh.toFixed(3)}</span>
        </div>
        <svg viewBox="0 0 400 56" className="h-14 w-full rounded bg-eclipse/50 border border-mineral/60" role="img" aria-label="Frechet-Hoeffding bound bar">
          <line x1={8} y1={28} x2={392} y2={28} stroke="#334155" strokeWidth="3" />
          <line
            x1={pctPos(analysis.fhLow) * 3.84 + 8}
            y1={28}
            x2={pctPos(analysis.fhHigh) * 3.84 + 8}
            y2={28}
            stroke="#64748B"
            strokeWidth="8"
          />
          <circle cx={pctPos(analysis.pInd) * 3.84 + 8} cy={28} r={6} fill="#94A3B8" />
          <circle cx={pctPos(analysis.pCopula) * 3.84 + 8} cy={28} r={7} fill="#10B981" />
        </svg>
      </div>

      <div className="rounded-xl border border-mineral bg-eclipse/60 p-4 text-sm text-ion-1">
        {novaComment}
      </div>

      <div className="flex flex-wrap gap-3">
        <Link href="/codex/04" className="btn btn-ghost">Back: Codex #04 (Kneeldown Clock)</Link>
        <Link href="/codex/06" className="btn btn-primary">Next: Codex #06 (SHA-256 Seals)</Link>
        <Link href="/parlay-mri" className="btn btn-ghost">Open Parlay X-Ray</Link>
        <Link href="/ev" className="btn btn-ghost">Live Correlated Scanner</Link>
      </div>
    </div>
  );
}
