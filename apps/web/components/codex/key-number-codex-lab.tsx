"use client";

import { useMemo, useState } from "react";
import Link from "next/link";

function normCdf(z: number): number {
  const t = 1 / (1 + 0.2316419 * Math.abs(z));
  const d = 0.3989423 * Math.exp((-z * z) / 2);
  const prob = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
  return z > 0 ? 1 - prob : prob;
}

const KEY_BONUS: Readonly<Record<number, number>> = {
  3: 0.088,
  "-3": 0.088,
  7: 0.056,
  "-7": 0.056,
  6: 0.024,
  "-6": 0.024,
  4: 0.021,
  "-4": 0.021,
  10: 0.032,
  "-10": 0.032,
};

function computeMarginLattice(expectedMeanMargin: number): Array<{ margin: number; gaussian: number; lattice: number }> {
  const sigma = 13.4;
  const rows: Array<{ margin: number; gaussian: number; lattice: number }> = [];
  let sumG = 0;
  let sumL = 0;
  for (let m = -14; m <= 14; m += 1) {
    if (m === 0) continue; // Rare tie mass
    const g = normCdf((m + 0.5 - expectedMeanMargin) / sigma) - normCdf((m - 0.5 - expectedMeanMargin) / sigma);
    const l = g + (KEY_BONUS[m] ?? 0) * Math.exp(-Math.abs(m - expectedMeanMargin) / 14);
    rows.push({ margin: m, gaussian: g, lattice: l });
    sumG += g;
    sumL += l;
  }
  return rows.map((r) => ({
    margin: r.margin,
    gaussian: r.gaussian / sumG,
    lattice: r.lattice / sumL,
  }));
}

export function KeyNumberCodexLab(): JSX.Element {
  const [spread, setSpread] = useState<number>(-3.0);

  const analysis = useMemo(() => {
    const dist = computeMarginLattice(spread);
    let gaussCover = 0;
    let latticeCover = 0;
    let key3Mass = 0;
    let key7Mass = 0;
    for (const r of dist) {
      if (r.margin > -spread) {
        gaussCover += r.gaussian;
        latticeCover += r.lattice;
      }
      if (Math.abs(r.margin) === 3) key3Mass += r.lattice;
      if (Math.abs(r.margin) === 7) key7Mass += r.lattice;
    }
    return { dist, gaussCover, latticeCover, key3Mass, key7Mass };
  }, [spread]);

  const novaComment = useMemo(() => {
    if (Math.abs(Math.abs(spread) - 3.0) <= 0.5) {
      return "Nova: Welcome to the dead-zone at 3. Smooth bell curves pretend half-points cost the same everywhere. NFL scoring lattices make -2.5 vs -3.5 a massive structural jump.";
    }
    if (Math.abs(Math.abs(spread) - 7.0) <= 0.5) {
      return "Nova: Sitting right on 7 - the second highest touchdown spike on the NFL scoring lattice.";
    }
    return "Nova: Drag the spread across -2.5, -3.0, and -3.5 or -6.5 to -7.5 to watch key-number scoring spikes deform the bell curve.";
  }, [spread]);

  return (
    <div className="surface-card border border-mineral p-6 sm:p-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#FF4D2E]">
            GSE Math Codex - Episode 03 - Discrete NFL Scoring Lattice
          </p>
          <h2 className="mt-2 font-display text-3xl uppercase tracking-tight text-white">
            Smooth Gaussian vs NFL 3 &amp; 7 Lattice Tilting
          </h2>
        </div>
        <div className="w-full max-w-xs">
          <label htmlFor="keynum-spread" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Favorite Spread Line</span>
            <strong className="text-white">{spread > 0 ? `+${spread.toFixed(1)}` : spread.toFixed(1)}</strong>
          </label>
          <input
            id="keynum-spread"
            type="range"
            min={-10.5}
            max={10.5}
            step={0.5}
            value={spread}
            onChange={(e) => setSpread(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-ion-2">Smooth Bell Curve Mass (&gt;3 Margin)</div>
          <div className="mt-1 font-display text-3xl text-ion-1">{(analysis.gaussCover * 100).toFixed(1)}</div>
        </div>
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-verify">Tilted NFL Lattice Cover Index</div>
          <div className="mt-1 font-display text-3xl text-verify">{(analysis.latticeCover * 100).toFixed(1)}</div>
        </div>
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-[#FF4D2E]">3 &amp; 7 Lattice Weight Share</div>
          <div className="mt-1 font-display text-3xl text-white">
            {((analysis.key3Mass + analysis.key7Mass) * 100).toFixed(1)} pts
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
        <div className="flex h-36 items-end gap-1">
          {analysis.dist.map((d) => {
            const isKey = Math.abs(d.margin) === 3 || Math.abs(d.margin) === 7;
            const h = Math.min(100, Math.round(d.lattice * 900));
            return (
              <div key={d.margin} className="flex flex-1 flex-col items-center justify-end gap-1">
                <div
                  className={`w-full rounded-t ${isKey ? "bg-[#FF4D2E]" : "bg-verify/60"}`}
                  style={{ height: `${Math.max(4, h)}%` }}
                  title={`Margin ${d.margin}: ${(d.lattice * 100).toFixed(2)}`}
                />
                {Math.abs(d.margin) % 2 === 1 ? (
                  <span className="font-mono text-[9px] text-ion-2">{d.margin}</span>
                ) : (
                  <span className="h-3" />
                )}
              </div>
            );
          })}
        </div>
      </div>

      <div className="rounded-xl border border-mineral bg-eclipse/60 p-4 text-sm text-ion-1">
        {novaComment}
      </div>

      <div className="flex flex-wrap gap-3">
        <Link href="/codex/02" className="btn btn-ghost">Back: Codex #02 (Sobol)</Link>
        <Link href="/codex/04" className="btn btn-primary">Next: Codex #04 (Kneeldown Clock)</Link>
        <Link href="/codex" className="btn btn-ghost">All Codex Labs</Link>
        <Link href="/ev" className="btn btn-ghost">Live Price-Gap Scanner</Link>
      </div>
    </div>
  );
}
