import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { CurrentEngineWalkForwardShowcase } from "@/components/record/current-engine-walkforward-showcase";
import { PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS } from "@/lib/ledger/public-record";
import {
  formatUnits,
  formatVerifiedAt,
  formatWlp,
  verifiedLedger,
} from "@/lib/ledger/verified-ledger-view";

export const metadata: Metadata = {
  title: { absolute: "Confidence & Grading Standards | Galaxy Sports Edge" },
  description:
    "Plain-English guide to how Galaxy Sports Edge grades every official pick, scores conviction from 1 to 100, and tracks our 200-play season milestone.",
  alternates: { canonical: "/calibration" },
};

export default function CalibrationProofRoomPage(): JSX.Element {
  const ledger = verifiedLedger;
  const gate = ledger.official.gate;
  const buckets = ledger.official.confidenceBuckets;
  const maxCount = Math.max(1, ...buckets.map((b) => b.count));

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        {/* Header */}
        <p className="eyebrow uppercase tracking-[0.22em]">Public Record Standards</p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Confidence &amp; Grading
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Every official pick is digitally time-stamped and locked before kickoff, graded flat 1-unit
          and weighted side by side, and scored on a simple 1 to 100 conviction scale.
        </p>
        <p className="mt-3 font-mono text-[11px] text-ion-2">
          Updated {formatVerifiedAt(ledger.generatedAt)} · same public ledger as /record · read-only
        </p>

        {/* 3 Simple Stat Cards */}
        <section className="mt-10 grid gap-6 sm:grid-cols-3">
          <div className="surface-card p-6">
            <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ion-2">
              Official Member Record
            </div>
            <div className="mt-2 font-display text-4xl text-verify">
              {formatWlp(ledger.official.wlp)}
            </div>
            <div className="mt-2 text-xs text-ion-2">
              {formatUnits(ledger.official.units.total)} weighted ·{" "}
              {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u across{" "}
              {ledger.official.units.coveredPicks} priced plays
            </div>
          </div>

          <div className="surface-card p-6">
            <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ion-2">
              Time-Stamped Before Kickoff
            </div>
            <div className="mt-2 font-display text-4xl text-verify">
              {ledger.commitments.fullyVerified.toLocaleString("en-US")}
            </div>
            <div className="mt-2 text-xs text-ion-2">
              Pre-game receipts locked so nothing can ever be edited or deleted after kickoff.
            </div>
          </div>

          <div className="surface-card p-6">
            <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ion-2">
              Long-Term Milestone
            </div>
            <div className="mt-2 font-display text-4xl text-ion-white">
              {gate.clvBackedSettled} / {gate.target}
            </div>
            <div className="mt-2 text-xs text-ion-2">
              Official member card plays settled toward our {gate.target}-play milestone (separate
              from {ledger.pipeline.wlp.settled.toLocaleString("en-US")} graded multi-sport model
              &amp; prop evaluations).
            </div>
          </div>
        </section>

        {/* Non-Live Current-Engine Pre-Kickoff Replay & Multi-Sport Proof */}
        <CurrentEngineWalkForwardShowcase />

        {/* Conviction Tiers */}
        <section className="mt-10 surface-card p-6 sm:p-8">
          <h2 className="font-display text-2xl uppercase tracking-tight">
            Where Official Plays Sit · Conviction Tiers
          </h2>
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ion-2">
            Every official member release is scored out of 100 and grouped by tier below. Higher
            conviction scores are tracked separately so every tier has to prove itself against real
            settled results.
          </p>
          <div className="mt-6 space-y-3">
            {buckets.map((b) => (
              <div key={b.label} className="flex items-center gap-4">
                <div className="w-24 shrink-0 font-mono text-xs text-ion-1">{b.label} / 100</div>
                <div className="h-5 flex-1 overflow-hidden rounded border border-mineral bg-eclipse">
                  <div
                    className="h-full bg-verify/70"
                    style={{ width: `${Math.round((b.count / maxCount) * 100)}%` }}
                  />
                </div>
                <div className="w-20 shrink-0 text-right font-mono text-xs text-ion-white">
                  {b.count} plays
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Our 3 Grading Rules */}
        <section className="mt-10 surface-card p-6 sm:p-8">
          <h2 className="font-display text-2xl uppercase tracking-tight">Our 3 Grading Rules</h2>
          <ol className="mt-4 max-w-3xl list-decimal space-y-2.5 pl-5 text-sm leading-relaxed text-ion-1">
            <li>Every official play is time-stamped and locked before kickoff.</li>
            <li>Flat 1-unit and weighted unit totals are always displayed side by side.</li>
            <li>
              Official win-rate percentages publish once {gate.target} settled plays are in the
              books so short hot streaks are never hyped.
            </li>
          </ol>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/record" className="btn btn-primary">
              View Official Record
            </Link>
            <Link href="/picks" className="btn btn-ghost">
              See Today&apos;s Picks
            </Link>
            <Link href="/board" className="btn btn-ghost">
              Full Board
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
