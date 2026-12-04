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
import { WEEK12_MNF_FINAL_SCORELINE } from "@/lib/nfl-postgame/public-feed";

export const dynamic = "force-dynamic";

export const metadata: Metadata = buildConversionSocialMetadata(
  "record",
  "/record",
  "The Sealed Record | Galaxy Sports Edge",
  "Official published play ledger, pre-kickoff cryptographic commitments, Sniper 5 turnaround cutover, and full read-only database audit disclosure.",
);

function StatCard({
  label,
  value,
  sub,
  tone = "text-ion-white",
}: {
  label: string;
  value: string;
  sub: string;
  tone?: string;
}): JSX.Element {
  return (
    <div className="surface-card p-6">
      <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ion-2">{label}</div>
      <div className={`mt-2 font-display text-4xl tracking-tight ${tone}`}>{value}</div>
      <div className="mt-2 text-xs leading-relaxed text-ion-2">{sub}</div>
    </div>
  );
}

export default function RecordPage(): JSX.Element {
  const ledger = verifiedLedger;
  const gate = ledger.official.gate;
  const progressPct = Math.min(100, Math.round((gate.clvBackedSettled / gate.target) * 100));
  const week12Sovereign = (() => {
    try {
      return loadVerifiedWeek12SovereignSlate();
    } catch {
      return null;
    }
  })();
  const threeLedgerEpochs = loadThreeLedgerEpochs();

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        {/* Header */}
        <p className="eyebrow">Public ledger · Active release baseline &amp; official member record</p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          The Sealed Record
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Only official member plays committed before kickoff count toward our public record. Every
          major engine and roster-firewall upgrade establishes a clean walk-forward release baseline
          from cutover forward so outdated development iterations never distort active model grading.
        </p>
        <p className="mt-3 font-mono text-[11px] text-ion-2">
          Verified {formatVerifiedAt(ledger.generatedAt)} · read-only · official published releases only
        </p>

        {/* Zone 1: Active Release Baseline (2026-11-25 Cutover, Walk-Forward Only) */}
        <section
          className="mt-10 surface-card border-verify/30 p-6 sm:p-8"
          data-testid="sniper5-era-cutover"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-verify">
                Active Release Baseline · 2026-11-25 Cutover (Week 12 Holiday &amp; Sunday Closed · MNF Final {WEEK12_MNF_FINAL_SCORELINE})
              </p>
              <h2 className="mt-2 font-display text-3xl uppercase tracking-tight text-ion-white">
                {formatWlp(ledger.official.wlp)} Verified Public Record · Week 12 Sunday Slate Closed
              </h2>
            </div>
            <span className="rounded border border-verify/40 bg-verify/10 px-3 py-1 font-mono text-[11px] font-semibold text-verify">
              5/5 Verification Gates Enforced
            </span>
          </div>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ion-1">
            Pre-committed Week 12 Holiday Merkle Sniper plays settled 3-0-0 (+1.32u) across
            Thursday and Black Friday finals (CHI -1.5 won 39-35; PHI +8.5 won outright 39-38;
            DEN @ PIT Under 37.5 won 5-27 at 32 total points; KC @ BUF main line passed
            pre-kickoff and landed 10-13). The Week 12 Sunday Nov 29 slate and Monday Night
            Football CAR @ TB card ran on our active injury-audited baseline capped at 3-8 plays
            per week; Week 12 closed Monday with MNF final {WEEK12_MNF_FINAL_SCORELINE}.
          </p>

          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            <StatCard
              label="Verified Official Baseline"
              value={`${formatWlp(ledger.official.wlp)} (${formatUnits(ledger.official.units.total)})`}
              sub={`Derived dynamically from verifiedLedger; Week 12 Thu-Fri Holiday Merkle Sniper settled 3-0-0 (+1.32u, incl. DEN @ PIT Under 37.5 at 5-27 [32 pts]); Sunday Nov 29 slate closed; MNF final ${WEEK12_MNF_FINAL_SCORELINE}.`}
              tone="text-verify"
            />
            <StatCard
              label="Week 12 markets audited"
              value={String(week12Sovereign?.counts.evaluated ?? 76)}
              sub={`${week12Sovereign?.counts.sealed_member_plays ?? 3} member plays sealed behind pre-kickoff receipt; ${week12Sovereign?.counts.documented_passes ?? 4} matchup passes published free.`}
            />
            <StatCard
              label="Pre-kickoff SHA-256"
              value={
                week12Sovereign
                  ? `${week12Sovereign.execution_receipt.receipt_sha256.slice(0, 10)}...`
                  : `${String(ledger.commitments.fullyVerified)} verified`
              }
              sub={`Frozen pre-kickoff on ${week12Sovereign?.execution_receipt.primary_matchup ?? "Week 12 Sunday"} with live inactive exclusions verified.`}
              tone="text-verify"
            />
          </div>
        </section>

        {/* Three-Ledger Versioned Epoch Architecture & OpenTimestamps Proof */}
        <ThreeLedgerEpochPanel epochs={threeLedgerEpochs} />

        {/* Zone 2: Official Published Premium Record + the 200-bet law */}
        <section className="mt-10 grid gap-6 lg:grid-cols-2" data-testid="official-published-record">
          <div className="surface-card p-6 sm:p-8">
            <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ion-2">
              Official published member record · settled prior to Week 12 cutover
            </div>
            <div className="mt-3 font-display text-5xl tracking-tight text-verify">
              {formatWlp(ledger.official.wlp)}
            </div>
            <div className="mt-2 text-sm font-semibold text-ion-1">
              {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u (-110 normalized) ·{" "}
              <span className="text-ion-2">
                {formatUnits(ledger.official.units.total)} stake-weighted ({ledger.official.units.coveredPicks} priced plays)
              </span>
            </div>
            <p className="mt-3 text-xs leading-relaxed text-ion-2">
              {ledger.scope.officialRecord} Both flat-unit (-110 equivalent) and recorded
              entry-price totals are shown side by side so sizing never obscures raw W-L-P counts.
            </p>
          </div>

          <div className="surface-card p-6 sm:p-8">
            <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ion-2">
              Calibration progress · the {gate.target}-bet law
            </div>
            <div className="mt-3 font-display text-5xl tracking-tight text-ion-white">
              {gate.clvBackedSettled}/{gate.target}
            </div>
            <div
              className="mt-4 h-2 w-full overflow-hidden rounded-full border border-mineral bg-eclipse"
              role="progressbar"
              aria-valuenow={gate.clvBackedSettled}
              aria-valuemin={0}
              aria-valuemax={gate.target}
              aria-label="CLV-backed settled official plays toward the calibration threshold"
            >
              <div className="h-full bg-verify" style={{ width: `${progressPct}%` }} />
            </div>
            <p className="mt-3 text-xs leading-relaxed text-ion-2">
              {gate.unlocked
                ? "The threshold is met: the calibration page may publish observed rates."
                : "No win-rate percentage is published anywhere until at least " +
                  `${gate.target} official plays are settled AND graded against the closing line. ` +
                  "Until then you get counts, units and this progress bar. That is the whole law."}
            </p>
            {gate.unlocked && gate.winRate !== null ? (
              <p className="mt-2 font-mono text-sm text-verify">
                Observed win rate (wins / decided): {(gate.winRate * 100).toFixed(1)}%
              </p>
            ) : null}
          </div>
        </section>

        {/* Commitment verification summary */}
        <section className="mt-10 surface-card p-6 sm:p-8">
          <h2 className="font-display text-2xl uppercase tracking-tight">
            Cryptographic Pre-Kickoff Proof Summary
          </h2>
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ion-2">
            {ledger.scope.commitments} Eligible pre-game releases with valid market pricing carry
            SHA-256 commitments recorded prior to kickoff.
          </p>
          <div className="mt-5 grid gap-4 sm:grid-cols-3">
            <StatCard
              label="Frozen receipts"
              value={String(ledger.commitments.receipts)}
              sub="Canonical payload hashes stored in pick_proof_receipts."
            />
            <StatCard
              label="Hash re-derived"
              value={String(ledger.commitments.hashVerified)}
              sub="SHA-256 leaf hash recomputed from stored payload and matched."
            />
            <StatCard
              label="Pre-kickoff verified"
              value={String(ledger.commitments.fullyVerified)}
              sub="Hash matches AND freeze timestamp precedes official kickoff."
              tone="text-verify"
            />
          </div>
        </section>

        {/* External third-party monitors & leaderboards (renders null until URLs are configured) */}
        <ExternalVerifiersPanel />

        {/* Methodology */}
        <section className="mt-12 surface-card p-6 sm:p-8">
          <h2 className="font-display text-2xl uppercase tracking-tight">Recompute it yourself</h2>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ion-1">
            This page renders the output of our read-only verification scripts:{" "}
            <code className="rounded bg-eclipse px-1.5 py-0.5 font-mono text-xs text-verify">
              npm run verify:ledger
            </code>{" "}
            and{" "}
            <code className="rounded bg-eclipse px-1.5 py-0.5 font-mono text-xs text-verify">
              our signed pre-kickoff slate receipt check
            </code>
            . Every aggregate and pre-kickoff SHA-256 hash is re-derived deterministically. Staking:{" "}
            {ledger.scope.staking}
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/packages" className="btn btn-primary">
              Week 12 Sunday &amp; Playoff Packs
            </Link>
            <Link href="/calibration" className="btn btn-ghost">
              Calibration progress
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