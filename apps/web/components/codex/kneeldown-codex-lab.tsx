"use client";

import { useMemo, useState } from "react";
import Link from "next/link";

export interface KneeldownAnalysis {
  readonly kneelSnaps: number;
  readonly fullRuns: number;
  readonly drainableSeconds: number;
  readonly canKneelOut: boolean;
  readonly smoothWinProb: number;
  readonly rule4WinProb: number;
}

export function evaluateKneeldownState(
  lead: number,
  oppTimeouts: number,
  secondsLeft: number,
  down: number,
): KneeldownAnalysis {
  const safeDown = Math.min(3, Math.max(1, Math.round(down)));
  const safeTimeouts = Math.min(3, Math.max(0, Math.round(oppTimeouts)));
  const kneelSnaps = 4 - safeDown;
  const fullRuns = Math.max(0, kneelSnaps - safeTimeouts);
  const drainableSeconds = fullRuns * 40 + kneelSnaps * 2;
  const canKneelOut = lead > 0 && secondsLeft <= drainableSeconds;
  const horizonSigma = 13.4 * Math.sqrt(Math.max(1, secondsLeft) / 3600);
  const smoothWinProb = 1 / (1 + Math.exp(-lead / Math.max(0.05, horizonSigma)));
  const rule4WinProb = canKneelOut ? 1.0 : smoothWinProb;

  return {
    kneelSnaps,
    fullRuns,
    drainableSeconds,
    canKneelOut,
    smoothWinProb,
    rule4WinProb,
  };
}

export function KneeldownCodexLab(): JSX.Element {
  const [lead, setLead] = useState<number>(4);
  const [oppTimeouts, setOppTimeouts] = useState<number>(1);
  const [secondsLeft, setSecondsLeft] = useState<number>(80);
  const [down, setDown] = useState<number>(1);

  const analysis = useMemo(
    () => evaluateKneeldownState(lead, oppTimeouts, secondsLeft, down),
    [lead, oppTimeouts, secondsLeft, down],
  );

  const novaComment = useMemo(() => {
    if (analysis.canKneelOut) {
      return `Game locked: with ${analysis.kneelSnaps} kneeldowns and ${oppTimeouts} defense timeout(s), the offense can burn ${analysis.drainableSeconds}s while only ${secondsLeft}s are left. Real win odds = 1.0000.`;
    }
    return `Game still open: the offense can kneel off ${analysis.drainableSeconds}s, leaving ${secondsLeft - analysis.drainableSeconds}s on the clock. The defense still gets another shot.`;
  }, [analysis, oppTimeouts, secondsLeft]);

  const maxBar = Math.max(240, analysis.drainableSeconds, secondsLeft);
  const drainPct = Math.min(100, Math.round((analysis.drainableSeconds / maxBar) * 100));
  const remPct = Math.min(100, Math.round((secondsLeft / maxBar) * 100));

  return (
    <div className="surface-card border border-mineral p-6 sm:p-8 space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#FF4D2E]">
            Guide #04 - Late-Game Clock Math
          </p>
          <h2 className="mt-2 font-display text-3xl uppercase tracking-tight text-white">
            Can the Offense Kneel Out the Clock?
          </h2>
        </div>
        <span
          className={`rounded border px-3 py-1.5 font-mono text-xs uppercase tracking-wider ${
            analysis.canKneelOut
              ? "border-verify/60 bg-verify/15 text-verify"
              : "border-[#FF4D2E]/60 bg-[#FF4D2E]/15 text-[#FF4D2E]"
          }`}
        >
          {analysis.canKneelOut ? "TERMINAL KNEELDOWN ABSORPTION" : "OPEN DIFFUSION WINDOW"}
        </span>
      </div>

      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="kd-lead" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Offense Lead</span>
            <strong className="text-white">+{lead} pts</strong>
          </label>
          <input
            id="kd-lead"
            type="range"
            min={1}
            max={14}
            step={1}
            value={lead}
            onChange={(e) => setLead(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
        <div>
          <label htmlFor="kd-to" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Defense Timeouts</span>
            <strong className="text-white">{oppTimeouts}</strong>
          </label>
          <input
            id="kd-to"
            type="range"
            min={0}
            max={3}
            step={1}
            value={oppTimeouts}
            onChange={(e) => setOppTimeouts(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
        <div>
          <label htmlFor="kd-sec" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Clock Remaining</span>
            <strong className="text-white">{secondsLeft}s</strong>
          </label>
          <input
            id="kd-sec"
            type="range"
            min={10}
            max={240}
            step={5}
            value={secondsLeft}
            onChange={(e) => setSecondsLeft(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
        <div>
          <label htmlFor="kd-down" className="flex justify-between font-mono text-xs text-ion-1">
            <span>Current Down</span>
            <strong className="text-white">
              {down === 1 ? "1st & 10" : down === 2 ? "2nd" : "3rd"}
            </strong>
          </label>
          <input
            id="kd-down"
            type="range"
            min={1}
            max={3}
            step={1}
            value={down}
            onChange={(e) => setDown(Number(e.target.value))}
            className="mt-2 w-full accent-[#FF4D2E]"
          />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-ion-2">Seconds Offense Can Burn ({analysis.fullRuns} x 40s + {analysis.kneelSnaps} x 2s)</div>
          <div className="mt-1 font-display text-3xl text-white">{analysis.drainableSeconds}s</div>
        </div>
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-ion-2">Simple Clock Estimate</div>
          <div className="mt-1 font-display text-3xl text-ion-1">{analysis.smoothWinProb.toFixed(4)}</div>
        </div>
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
          <div className="font-mono text-xs text-verify">Real Win Chance (With Kneeldowns)</div>
          <div className="mt-1 font-display text-3xl text-verify">{analysis.rule4WinProb.toFixed(4)}</div>
        </div>
      </div>

      <div className="rounded-xl border border-mineral bg-obsidian/70 p-4 space-y-3">
        <div className="flex justify-between font-mono text-xs text-ion-2">
          <span>Max Legal Kneel Burn: {analysis.drainableSeconds}s</span>
          <span>Game Clock Left: {secondsLeft}s</span>
        </div>
        <div className="space-y-2">
          <div className="h-4 w-full overflow-hidden rounded bg-eclipse">
            <div className="h-full bg-verify transition-all" style={{ width: `${drainPct}%` }} />
          </div>
          <div className="h-4 w-full overflow-hidden rounded bg-eclipse">
            <div className="h-full bg-[#FF4D2E] transition-all" style={{ width: `${remPct}%` }} />
          </div>
        </div>
        <p className="font-mono text-[11px] text-ion-2">
          When the green bar reaches or passes the orange bar, the offense can kneel out the clock safely.
        </p>
      </div>

      <div className="rounded-xl border border-mineral bg-eclipse/60 p-4 text-sm text-ion-1">
        {novaComment}
      </div>

      <div className="flex flex-wrap gap-3">
        <Link href="/codex/03" className="btn btn-ghost">Back: Guide #03</Link>
        <Link href="/codex/05" className="btn btn-primary">Next: Guide #05 (Parlay Legs)</Link>
        <Link href="/codex" className="btn btn-ghost">All 6 Guides</Link>
      </div>
    </div>
  );
}
