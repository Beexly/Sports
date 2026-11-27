"use client";

import { useMemo, useState } from "react";
import Link from "next/link";

interface HistoricalExampleGame {
  readonly id: string;
  readonly matchup: string;
  readonly scoreLabel: string;
  readonly winnerPicked: string;
  readonly outcome: 0 | 1;
  readonly defaultProb: number;
  readonly note: string;
}

const WEEK11_EXERCISES: readonly HistoricalExampleGame[] = [
  {
    id: "phi-pit",
    matchup: "PIT @ PHI (Week 11 Final)",
    scoreLabel: "PHI 19, PIT 16",
    winnerPicked: "Philadelphia side",
    outcome: 1,
    defaultProb: 62,
    note: "Red-zone drive efficiency held on late fourth quarter snaps.",
  },
  {
    id: "bal-car",
    matchup: "BAL @ CAR (Week 11 Final)",
    scoreLabel: "CAR 35, BAL 33",
    winnerPicked: "Carolina home dog",
    outcome: 1,
    defaultProb: 56,
    note: "Carolina early-down script kept pace with Baltimore explosive passing.",
  },
  {
    id: "jax-nyg",
    matchup: "JAX @ NYG (Week 11 Final)",
    scoreLabel: "JAX 18, NYG 23 (Mock Tout Side: JAX)",
    winnerPicked: "Jacksonville road favorite",
    outcome: 0,
    defaultProb: 54,
    note: "If a capper screamed 95 on Jacksonville here, one loss detonates (0.95 - 0)^2 = 0.9025.",
  },
];

function computePlayPenalty(probPct: number, outcome: 0 | 1): number {
  const f = Math.min(0.99, Math.max(0.5, probPct / 100));
  return (f - outcome) ** 2;
}

export function BrierCodexLab(): JSX.Element {
  const [probs, setProbs] = useState<readonly [number, number, number]>([62, 56, 54]);

  const breakdown = useMemo(() => {
    const items = WEEK11_EXERCISES.map((game, idx) => {
      const pct = probs[idx] ?? game.defaultProb;
      const f = Number((pct / 100).toFixed(2));
      const penalty = computePlayPenalty(pct, game.outcome);
      return { game, pct, f, penalty };
    });
    const meanBrier = items.reduce((acc, it) => acc + it.penalty, 0) / items.length;
    return { items, meanBrier };
  }, [probs]);

  const beatsCoin = breakdown.meanBrier < 0.25;
  const maxSlider = Math.max(...probs);

  const novaVoice = useMemo(() => {
    if (probs[0] === 95 && probs[1] === 95 && probs[2] === 95) {
      return "Nova: Two-and-one looks heroic in a graphic. Squared error puts him at 0.3025 - losing straight up to a quarter.";
    }
    if (!beatsCoin && maxSlider >= 85) {
      return "Nova: Oof. Squared error just taxed you heavily on one miss. Calling 95 means you only get to be wrong once in twenty.";
    }
    if (!beatsCoin) {
      return "Nova: Above 0.2500 means a literal quarter beat this slip. Dial the heat back where uncertainty is real.";
    }
    if (breakdown.meanBrier < 0.16) {
      return "Nova: Sharp, honest probability mass - rewarded without bluffing certainty. Everybody else hides their misses.";
    }
    return "Nova: Under the 0.2500 coin benchmark. Respectable calibration - drag Jacksonville to 95 if you want to watch the Bluff Tax explode.";
  }, [probs, beatsCoin, maxSlider, breakdown.meanBrier]);

  const curvePoints = useMemo(() => {
    const pts: string[] = [];
    for (let x = 50; x <= 99; x += 2) {
      const f = x / 100;
      const lossPenalty = f * f;
      const sx = ((x - 50) / 49) * 300 + 20;
      const sy = 110 - lossPenalty * 92;
      pts.push(`${sx.toFixed(1)},${sy.toFixed(1)}`);
    }
    return pts.join(" ");
  }, []);

  const thirdDotX = ((probs[2] - 50) / 49) * 300 + 20;
  const thirdDotPenalty = computePlayPenalty(probs[2], 0);
  const thirdDotY = 110 - thirdDotPenalty * 92;

  return (
    <div className="space-y-8">
      <div className="surface-card border border-mineral p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#FF4D2E]">
              GSE Math Codex - Episode 01 - Glenn W. Brier (1950)
            </p>
            <h2 className="mt-2 font-display text-3xl uppercase tracking-tight text-white">
              Interactive 3-Play Bluff Tax Lab
            </h2>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setProbs([95, 95, 95])}
              className="rounded border border-[#FF4D2E] bg-[#FF4D2E]/15 px-4 py-2 font-mono text-xs font-bold uppercase tracking-wider text-[#FF4D2E] transition hover:bg-[#FF4D2E] hover:text-white"
            >
              Simulate 95 Max-Heat Tout (2-1)
            </button>
            <button
              type="button"
              onClick={() => setProbs([62, 56, 54])}
              className="rounded border border-mineral px-4 py-2 font-mono text-xs uppercase tracking-wider text-ion-1 transition hover:border-white hover:text-white"
            >
              Reset Honest Model
            </button>
          </div>
        </div>

        <div className="mt-6 rounded-xl border border-mineral bg-eclipse/70 p-4 font-mono text-sm text-ion-1">
          BS = (1 / N) * sum((f_t - o_t)^2) &nbsp;|&nbsp; Coin-Flip Benchmark (0.50 on every game) ={" "}
          <strong className="text-white">0.2500</strong> (lower is better)
        </div>

        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          {breakdown.items.map(({ game, pct, f, penalty }, idx) => (
            <div key={game.id} className="rounded-xl border border-mineral bg-obsidian/70 p-5">
              <div className="flex items-center justify-between font-mono text-xs text-ion-2">
                <span>{game.matchup}</span>
                <span className={game.outcome === 1 ? "text-verify" : "text-[#FF4D2E]"}>
                  {game.outcome === 1 ? "HIT (o=1)" : "MISS (o=0)"}
                </span>
              </div>
              <div className="mt-1 font-display text-lg text-white">{game.scoreLabel}</div>
              <p className="mt-1 text-xs text-ion-2">{game.winnerPicked}</p>

              <label
                htmlFor={`codex-slider-${game.id}`}
                className="mt-4 flex items-center justify-between font-mono text-xs text-ion-1"
              >
                <span>Claimed Probability f_{idx + 1}</span>
                <span className="text-base font-bold text-white">{f.toFixed(2)}</span>
              </label>
              <input
                id={`codex-slider-${game.id}`}
                type="range"
                min={50}
                max={99}
                value={pct}
                onChange={(e) => {
                  const next = Number(e.target.value);
                  setProbs((prev) => {
                    const copy: [number, number, number] = [prev[0], prev[1], prev[2]];
                    copy[idx] = next;
                    return copy;
                  });
                }}
                className="mt-2 w-full accent-[#FF4D2E]"
              />
              <div className="mt-3 flex items-center justify-between font-mono text-xs">
                <span className="text-ion-2">({f.toFixed(2)} - {game.outcome})^2</span>
                <span className="font-bold text-white">{penalty.toFixed(4)}</span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-ion-2">{game.note}</p>
            </div>
          ))}
        </div>

        <div className="mt-8 grid gap-6 md:grid-cols-2">
          <div className="rounded-xl border border-mineral bg-eclipse/60 p-5">
            <div className="font-mono text-xs uppercase tracking-wider text-ion-2">
              Your 3-Game Brier Score
            </div>
            <div className="mt-2 flex items-baseline gap-4">
              <span
                className={`font-display text-5xl ${
                  beatsCoin ? "text-verify" : "text-[#FF4D2E]"
                }`}
              >
                {breakdown.meanBrier.toFixed(4)}
              </span>
              <span className="font-mono text-xs uppercase tracking-wider text-ion-1">
                {beatsCoin ? "Beats 0.2500 Coin Flip" : "Worse Than 0.2500 Coin Flip"}
              </span>
            </div>
            <div className="mt-4 rounded-lg border border-mineral/70 bg-obsidian/80 p-3 text-sm leading-relaxed text-ion-1">
              {novaVoice}
            </div>
          </div>

          <div className="rounded-xl border border-mineral bg-obsidian/70 p-5">
            <div className="font-mono text-xs uppercase tracking-wider text-ion-2">
              Squared Miss Penalty Curve: L(f, 0) = f^2
            </div>
            <svg
              viewBox="0 0 340 130"
              className="mt-2 h-32 w-full"
              role="img"
              aria-label="Quadratic Brier miss penalty curve"
            >
              <line x1="20" y1="87" x2="320" y2="87" stroke="#475569" strokeDasharray="4 4" />
              <text x="24" y="82" fill="#94A3B8" fontSize="9" fontFamily="monospace">
                Coin Flip Baseline (0.2500)
              </text>
              <polyline fill="none" stroke="#FF4D2E" strokeWidth="2.5" points={curvePoints} />
              <circle cx={thirdDotX} cy={thirdDotY} r="5.5" fill="#10B981" stroke="#FFFFFF" strokeWidth="1.5" />
            </svg>
            <p className="mt-1 font-mono text-[11px] text-ion-2">
              Play 3 miss dot: f={Number(probs[2] / 100).toFixed(2)} -&gt; squared tax{" "}
              {thirdDotPenalty.toFixed(4)}
            </p>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/calibration" className="btn btn-primary">
            Inspect Live Calibration Room
          </Link>
          <Link href="/ev" className="btn btn-ghost">
            Open Live Price-Gap Scanner
          </Link>
          <Link href="/pricing" className="btn btn-ghost">
            View Founding Plans
          </Link>
        </div>
      </div>
    </div>
  );
}
