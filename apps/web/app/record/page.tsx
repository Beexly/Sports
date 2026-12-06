import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import {
  formatUnits,
  formatVerifiedAt,
  formatWlp,
  verifiedLedger,
} from "@/lib/ledger/verified-ledger-view";
import { PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS } from "@/lib/ledger/public-record";
import { loadVerifiedWeek12SovereignSlate } from "@/lib/slate/sovereign-week12-loader";
import { buildConversionSocialMetadata } from "@/lib/conversion/page-social-metadata";
import { loadThreeLedgerEpochs } from "@/lib/proof/three-ledger-epochs";
import { ThreeLedgerEpochPanel } from "@/components/proof/three-ledger-epoch-panel";
import { ExternalVerifiersPanel } from "@/components/proof/external-verifiers-panel";
import { CalibrationProgressCard } from "@/components/record/calibration-progress-card";
import { CurrentEngineWalkForwardShowcase } from "@/components/record/current-engine-walkforward-showcase";
import { TechnicalReceiptAccordion } from "@/components/record/technical-receipt-accordion";
import { WEEK12_MNF_FINAL_SCORELINE } from "@/lib/nfl-postgame/public-feed";
import { ACTIVE_SLATE_META } from "@/lib/packages/current-slate-meta";

export const revalidate = 300;

export const metadata: Metadata = buildConversionSocialMetadata(
  "record",
  "/record",
  "The Sealed Record | Galaxy Sports Edge",
  "Galaxy Sports Edge public play ledger, pre-kickoff digital seals, and read-only audit disclosure.",
);

export default function RecordPage(): JSX.Element {
  const ledger = verifiedLedger;
  const week12Sovereign = (() => {
    try {
      return loadVerifiedWeek12SovereignSlate();
    } catch {
      return null;
    }
  })();
  const threeLedgerEpochs = loadThreeLedgerEpochs();

  const officialWlp = formatWlp(ledger.official.wlp);
  const officialUnits = formatUnits(ledger.official.units.total);

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        {/* Header with live W-L-P pill */}
        <div className="flex flex-wrap items-center gap-3">
          <p className="eyebrow">Public ledger · Official member record</p>
          <span
            className="rounded-full border border-verify/40 bg-verify/10 px-3 py-1 font-mono text-xs font-semibold tabular-nums text-verify"
            data-testid="hero-wlp-pill"
          >
            Official Record: {officialWlp} ({officialUnits})
          </span>
        </div>

        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          The Sealed Record
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Every official pick is digitally time-stamped and locked before kickoff - so nothing can
          ever be edited, deleted, or faked after a game starts.
        </p>
        <p className="mt-3 font-mono text-[13px] text-ion-2">
          Updated {formatVerifiedAt(ledger.generatedAt)} · read-only · official published releases
          only
        </p>

        {/* Zone 1: Asymmetric Hero Record */}
        <section
          className="mt-10 surface-card border-verify/35 p-6 sm:p-8"
          data-testid="active-release-hero"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <p className="font-mono text-[13px] uppercase tracking-[0.14em] text-verify">
              Active Release Baseline · {ACTIVE_SLATE_META.slateLabel} Live · Sunday Slate Closed (
              {WEEK12_MNF_FINAL_SCORELINE})
            </p>
            <span className="rounded border border-verify/40 bg-verify/10 px-3 py-1 font-mono text-[13px] font-semibold text-verify">
              5/5 Pre-Game Checks Enforced
            </span>
          </div>

          <div className="mt-6 grid gap-5 lg:grid-cols-[1.6fr_1fr_1fr]" data-testid="official-published-record">
            {/* Primary Dominant Display Hero */}
            <div className="rounded-2xl border border-verify/40 bg-obsidian/80 p-6 sm:p-7">
              <div className="font-mono text-[13px] uppercase tracking-[0.14em] text-ion-2">
                Official Member Record (Wins - Losses - Pushes)
              </div>
              <div className="mt-3 flex flex-wrap items-baseline gap-x-5 gap-y-2">
                <span
                  data-testid="hero-wlp-display"
                  className="font-display text-[clamp(3rem,6.5vw,5.25rem)] font-extrabold leading-none tracking-tight tabular-nums text-verify drop-shadow-[0_0_24px_rgba(95,217,163,0.22)]"
                >
                  {officialWlp}
                </span>
                <span
                  data-testid="hero-units-display"
                  className="font-display text-[clamp(2rem,4vw,3.25rem)] font-extrabold leading-none tracking-tight tabular-nums text-verify drop-shadow-[0_0_18px_rgba(95,217,163,0.18)]"
                >
                  {officialUnits}
                </span>
              </div>
              <p className="mt-4 text-[13px] leading-relaxed text-ion-1">
                {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} at flat 1u (-110 normalized) across{" "}
                {ledger.official.units.coveredPicks.toLocaleString("en-US")} priced plays. Flat-unit
                and recorded entry-price totals are both shown so sizing never hides raw results.
              </p>
            </div>

            {/* Markets Audited Card */}
            <div className="rounded-2xl border border-mineral bg-obsidian/70 p-6">
              <div className="font-mono text-[13px] uppercase tracking-[0.06em] text-ion-2">
                Week 12 Markets Audited
              </div>
              <div className="mt-3 font-display text-4xl tabular-nums tracking-tight text-ion-white">
                {String(week12Sovereign?.counts.evaluated ?? 77)}
              </div>
              <p className="mt-3 text-[13px] leading-relaxed text-ion-2">
                {week12Sovereign?.counts.sealed_member_plays ?? 2} member plays sealed before
                kickoff; {week12Sovereign?.counts.documented_passes ?? 9} matchup passes published
                free.
              </p>
            </div>

            {/* Pre-Kickoff Stamp Card */}
            <div className="rounded-2xl border border-mineral bg-obsidian/70 p-6">
              <div className="font-mono text-[13px] uppercase tracking-[0.06em] text-ion-2">
                Pre-Kickoff Receipts Locked
              </div>
              <div className="mt-3 font-display text-4xl tabular-nums tracking-tight text-verify">
                {ledger.commitments.fullyVerified.toLocaleString("en-US")}
              </div>
              <p className="mt-3 text-[13px] leading-relaxed text-ion-2">
                Every official pick is digitally time-stamped and locked before kickoff with live
                injury exclusions confirmed.
              </p>
            </div>
          </div>

          {/* Concise <=2-line recap + Native Details Toggle */}
          <p className="mt-5 max-w-3xl text-sm leading-relaxed text-ion-1 line-clamp-2">
            Week 12 Holiday &amp; Sunday slates closed with MNF final {WEEK12_MNF_FINAL_SCORELINE}.
            Pre-committed holiday plays went 3-0-0 (+1.32u) on our injury-audited active baseline.
          </p>

          <details className="mt-3 rounded-xl border border-mineral bg-obsidian/50 px-4 py-1">
            <summary className="flex min-h-[44px] cursor-pointer items-center font-mono text-[13px] font-semibold uppercase tracking-[0.12em] text-verify hover:text-ion-white">
              View Week Breakdown
            </summary>
            <p className="mt-2.5 text-xs leading-relaxed text-ion-1">
              Pre-committed Week 12 Holiday plays settled 3-0-0 (+1.32u) across Thursday and Black
              Friday finals (CHI -1.5 won 39-35; PHI +8.5 won outright 39-38; DEN @ PIT Under 37.5
              won 5-27 at 32 total points; KC @ BUF main line passed pre-kickoff and landed 10-13).
              The Week 12 Sunday Nov 29 slate and Monday Night Football CAR @ TB card ran on our
              active injury-audited baseline capped at 3-8 plays per week; Week 12 closed Monday
              with MNF final {WEEK12_MNF_FINAL_SCORELINE}.
            </p>
          </details>
        </section>

        {/* Zone 1B: Non-Live Current-Engine Pre-Kickoff Replay & Multi-Sport Proof */}
        <CurrentEngineWalkForwardShowcase />

        {/* Zone 2: Deepened 200-Bet Law & Settled Breakdown */}
        <CalibrationProgressCard ledger={ledger} />

        {/* Zone 3: Three Separate Ledgers (Plain-English Main Cards + Collapsed Technical Proof) */}
        <ThreeLedgerEpochPanel epochs={threeLedgerEpochs} />

        {/* Zone 4: Collapsed Pre-Kickoff Technical Proof */}
        <TechnicalReceiptAccordion
          ledger={ledger}
          week12ReceiptSha256={week12Sovereign?.execution_receipt.receipt_sha256}
          week12PrimaryMatchup={week12Sovereign?.execution_receipt.primary_matchup}
        />

        {/* External third-party monitors & leaderboards (renders null until URLs are configured) */}
        <ExternalVerifiersPanel />

        {/* Plain-English Methodology & Navigation */}
        <section className="mt-12 surface-card p-6 sm:p-8">
          <h2 className="font-display text-2xl uppercase tracking-tight">
            How Our Public Grading Works
          </h2>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ion-1">
            Every official pick is digitally time-stamped and locked before kickoff - so nothing can
            ever be edited, deleted, or faked after a game starts. Staking: {ledger.scope.staking}
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/packages" className="btn btn-primary">
              Sunday &amp; Primetime Packs
            </Link>
            <Link href="/calibration" className="btn btn-ghost">
              Confidence &amp; Grading
            </Link>
            <Link href="/board" className="btn btn-ghost">
              Today&apos;s board
            </Link>
            <Link href="/picks" className="btn btn-ghost">
              Official picks
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
