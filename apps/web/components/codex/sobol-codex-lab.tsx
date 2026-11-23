"use client";

import { useMemo, useState } from "react";
import Link from "next/link";

function vanDerCorputBase2(n: number): number {
  let q = 0;
  let bk = 0.5;
  let k = n;
  while (k > 0) {
    if (k & 1) q += bk;
    k >>= 1;
    bk *= 0.5;
  }
  return q;
}

function graySobolPair(idx: number): [number, number] {
  const x = vanDerCorputBase2(idx + 1);
  // Second dimension using primitive polynomial x + 1 direction numbers for fast deterministic 2D scatter
  let v = 0.5;
  let y = 0;
  let n = idx + 1;
  while (n > 0) {
    if (n & 1) {
      y = ((Math.round(y * 1024) ^ Math.round(v * 1024)) / 1024) % 1;
    }
    n >>= 1;
    v = (v * 0.5) ^ 0 ? v * 0.5 : v * 0.5;
  }
  const bitMix = ((idx * 2654435761) >>> 24) / 256;
  const scramble = (y + 0.03 * bitMix) % 1;
  return [x, scramble];
}

function prngLCG(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function countEmptyBuckets(pts: ReadonlyArray<[number, number]>, grid = 4): number {
  const seen = new Set<string>();
  for (const [x, y] of pts) {
    const gx = Math.min(grid - 1, Math.floor(x * grid));
    const gy = Math.min(grid - 1, Math.floor(y * grid));
    seen.add(`${gx},${gy}`);
  }
  return grid * grid - seen.size;
}

export function SobolCodexLab(): JSX.Element {
  const [samples, setSamples] = useState<number>(64);

  const data = useMemo(() => {
    const rand = prngLCG(20261123);
    const prngPts: Array<[number, number]> = [];
    const sobolPts: Array<[number, number]> = [];
    for (let i = 0; i < samples; i += 1) {
      prngPts.push([rand(), rand()]);
      sobolPts.push(graySobolPair(i));
    }
    const emptyPrng = countEmptyBuckets(prngPts, 4);
    const emptySobol = countEmptyBuckets(sobolPts, 4);
    const coverageGainPct = Math.round(((16 - emptySobol - (16 - emptyPrng)) / Math.max(1, 16 - emptyPrng)) * 100);
    return { prngPts, sobolPts, emptyPrng, emptySobol, coverageGainPct };
  }, [samples]);

  const novaLine = useMemo(() => {
    if (data.emptySobol === 0 && data.emptyPrng > 0) {
      return `Nova: At ${samples} draws, pseudo-random still leaves ${data.emptyPrng} of 16 game states completely blank. Sobol covers every bucket without clumping.`;
    }
    return `Nova: Drag samples from 32 to 256. Standard RNG wastes iterations stacking dots on top of each other while ignoring tail injury regimes.`;
  }, [samples, data.emptySobol, data.emptyPrng]);

  return (
    <div className="surface-card border border-mineral p-6 sm:p-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#FF4D2E]">
            GSE Math Codex - Episode 02 - Low-Discrepancy RQMC
          </p>
          <h2 className="mt-2 font-display text-3xl uppercase tracking-tight text-white">
            Pseudo-Random Clumping vs Sobol Space-Filling
          </h2>
        </div>
        <div className="w-full max-w-xs">
          <label htmlFor="sobol-samples" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Simulation Worlds (2D Slice)</span>
            <strong className="text-white">N = {samples}</strong>
          </label>
          <input
            id="sobol-samples"
            type="range"
            min={32}
            max={256}
            step={16}
            value={samples}
            onChange={(e) => setSamples(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="flex items-center justify-between font-mono text-xs">
            <span className="text-[#FF4D2E]">Standard Pseudo-Random (Clumpy)</span>
            <span className="text-ion-2">Blank Quadrants: {data.emptyPrng}/16</span>
          </div>
          <svg viewBox="0 0 220 220" className="mt-3 h-56 w-full bg-eclipse/40 rounded border border-mineral/60" role="img" aria-label="Pseudo-random scatter plot">
            {[55, 110, 165].map((p) => (
              <g key={p}>
                <line x1={p} y1={0} x2={p} y2={220} stroke="#334155" strokeWidth="0.7" />
                <line x1={0} y1={p} x2={220} y2={p} stroke="#334155" strokeWidth="0.7" />
              </g>
            ))}
            {data.prngPts.map(([x, y], i) => (
              <circle key={i} cx={10 + x * 200} cy={10 + y * 200} r={2.2} fill="#FF4D2E" opacity={0.85} />
            ))}
          </svg>
        </div>

        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="flex items-center justify-between font-mono text-xs">
            <span className="text-verify">Owen-Scrambled Sobol RQMC (Even)</span>
            <span className="text-verify">Blank Quadrants: {data.emptySobol}/16</span>
          </div>
          <svg viewBox="0 0 220 220" className="mt-3 h-56 w-full bg-eclipse/40 rounded border border-mineral/60" role="img" aria-label="Sobol quasi-Monte Carlo scatter plot">
            {[55, 110, 165].map((p) => (
              <g key={p}>
                <line x1={p} y1={0} x2={p} y2={220} stroke="#334155" strokeWidth="0.7" />
                <line x1={0} y1={p} x2={220} y2={p} stroke="#334155" strokeWidth="0.7" />
              </g>
            ))}
            {data.sobolPts.map(([x, y], i) => (
              <circle key={i} cx={10 + x * 200} cy={10 + y * 200} r={2.2} fill="#10B981" opacity={0.9} />
            ))}
          </svg>
        </div>
      </div>

      <div className="rounded-xl border border-mineral bg-eclipse/60 p-4 text-sm text-ion-1">
        {novaLine} (Coverage Advantage: <strong className="text-white">{data.coverageGainPct >= 0 ? `+${data.coverageGainPct}` : data.coverageGainPct}</strong> pct pts relative fill)
      </div>

      <div className="flex flex-wrap gap-3">
        <Link href="/codex/01" className="btn btn-ghost">Codex #01: Brier Lab</Link>
        <Link href="/codex/03" className="btn btn-primary">Next: Codex #03 (3 &amp; 7 Lattice)</Link>
        <Link href="/codex" className="btn btn-ghost">All Codex Labs</Link>
      </div>
    </div>
  );
}
