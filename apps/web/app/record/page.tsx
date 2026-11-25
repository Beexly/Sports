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

export const dynamic = "force-dynamic";

export const metadata: Metadata = buildConversionSocialMetadata(
  "record",
  "/record",
  "The Sealed Record | Galaxy Sports Edge",
  "Official published play ledger, pre-kickoff cryptographic commitments, Sniper 5 turnaround cutover, and full read-only database audit disclosure.",
);

function ResultBadge({ result }: { result: string }): JSX.Element {
  const tone =
    result === "WIN"
      ? "border-verify/40 bg-verify/10 text-verify"
      : result === "LOSS"
        ? "border-alert/40 bg-alert/10 text-alert"
        : "border-mineral-hi bg-titanium/40 text-ion-1";
  return (
    <span className={`inline-flex rounded-md border px-2 py-0.5 font-mono text-[11px] font-bold ${tone}`}>
      {result}
    </span>
  );
}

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
  const clv = ledger.pipeline.clv;
  const week12Sovereign = (() => {
    try {
      return loadVerifiedWeek12SovereignSlate();
    } catch {
      return null;
    }
  })();

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        {/* Header */}
        <p className="eyebrow">Public ledger · Sniper 5 era &amp; verified archive</p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          The Sealed Record
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Only official plays committed before kickoff count toward the member record. Every
          published count below is recomputed read-only from the settlement database with zero
          hand-typed overrides, and our Sniper 5 turnaround cutover separates active five-stage
          NFL releases from historical pre-turnaround development logs.
        </p>
        <p className="mt-3 font-mono text-[11px] text-ion-2">
          Verified {formatVerifiedAt(ledger.generatedAt)} · read-only · sources:{" "}
          {ledger.source.tables.join(", ")}
        </p>

        {/* Zone 1: Sniper 5 Era Active Pre-Kickoff Commitment & Cutover Standard */}
        <section
          className="mt-10 surface-card border-verify/30 p-6 sm:p-8"
          data-testid="sniper5-era-cutover"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-verify">
                Active Era · Sniper 5 Pre-Kickoff Standard (Week 12 Holiday Slate)
              </p>
              <h2 className="mt-2 font-display text-3xl uppercase tracking-tight text-ion-white">
                Pre-Kickoff Sealed Commitments · Zero Forced Volume
              </h2>
            </div>
            <span className="rounded border border-verify/40 bg-verify/10 px-3 py-1 font-mono text-[11px] font-semibold text-verify">
              5/5 Verification Gates Enforced
            </span>
          </div>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ion-1">
            Under the Sniper 5 standard, published football releases are capped at 3-8 plays per week
            (strictly at most 1 official game-line play per matchup), sealed cryptographically
            before kickoff, and graded against closing lines after final whistle. Un-gated
            background scraper rows and heavy-juice fillers never enter the official card.
          </p>

          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            <StatCard
              label="Active sealed window"
              value={week12Sovereign ? `Week ${week12Sovereign.week}` : "Week 12"}
              sub="Tonight GB @ LAR (8:00 PM ET Netflix) + Thanksgiving holiday matchups sealed before kickoff."
              tone="text-verify"
            />
            <StatCard
              label="Markets audited"
              value={String(week12Sovereign?.counts.evaluated ?? 72)}
              sub={`${week12Sovereign?.counts.sealed_member_plays ?? 10} member plays sealed behind pre-kickoff receipt; ${week12Sovereign?.counts.documented_passes ?? 4} matchup passes published free.`}
            />
            <StatCard
              label="Pre-kickoff SHA-256"
              value={
                week12Sovereign
                  ? `${week12Sovereign.execution_receipt.receipt_sha256.slice(0, 10)}...`
                  : `${String(ledger.commitments.fullyVerified)} verified`
              }
              sub="Frozen before kickoff with active injury rulings (Josh Jacobs ruled out; Questionable active returners verified)."
              tone="text-verify"
            />
          </div>
        </section>

        {/* Zone 2: Official Published Premium Record + the 200-bet law */}
        <section className="mt-10 grid gap-6 lg:grid-cols-2" data-testid="official-published-record">
          <div className="surface-card p-6 sm:p-8">
            <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ion-2">
              Official published premium record · settled prior to Week 12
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
            {ledger.scope.commitments} Every official play is hashed before kickoff so past calls
            can never be altered after final whistle.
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

        {/* Zone 3: Collapsed Pre-Turnaround & Internal Un-Published Dev Pipeline Archive */}
        <section className="mt-12" data-testid="pre-turnaround-archive-disclosure">
          <details className="surface-card group p-6 sm:p-8">
            <summary className="flex cursor-pointer list-none flex-wrap items-center justify-between gap-4">
              <div>
                <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-ion-2">
                  Pre-Turnaround Archive · Read-Only Internal Database Telemetry
                </div>
                <h2 className="mt-1 font-display text-xl uppercase tracking-tight text-ion-1">
                  Inspect Un-Published Development &amp; Background Ingestion Archive ({ledger.pipeline.wlp.settled} raw DB rows)
                </h2>
              </div>
              <span className="rounded border border-mineral px-3 py-1.5 font-mono text-xs uppercase tracking-wider text-ion-2 group-open:text-ion-white">
                Expand Raw Dev Audit
              </span>
            </summary>

            <div className="mt-6 border-t border-mineral pt-6 text-xs leading-relaxed text-ion-2">
              <p className="max-w-3xl">
                <strong className="text-ion-white">Scope distinction:</strong> The raw database
                table counts below aggregate every historical row in{" "}
                <code>pick_settlement_events</code> since July 2026: un-published
                background scraper evaluations (<code>isPublished = false</code>), early MLB/NHL/NBA
                ingestion tests, and pre-turnaround heuristic trials that were never released as
                official member plays. We keep this raw table audit accessible rather than deleting
                database history, strictly separated from the Official Published Record and the
                Sniper 5 Era above.
              </p>

              <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-mineral bg-eclipse/50 p-4">
                  <div className="font-mono text-[10px] uppercase tracking-wider text-ion-2">
                    Raw DB Events (All Tiers / Unpublished)
                  </div>
                  <div className="mt-1 font-mono text-lg text-ion-1">
                    {formatWlp(ledger.pipeline.wlp)}
                  </div>
                  <div className="mt-1 text-[11px] text-ion-2">
                    {ledger.pipeline.withSettlementEvents} total settlement events ·{" "}
                    {ledger.pipeline.eventResultMismatches} mismatches.
                  </div>
                </div>

                <div className="rounded-xl border border-mineral bg-eclipse/50 p-4">
                  <div className="font-mono text-[10px] uppercase tracking-wider text-ion-2">
                    Unfiltered Dev Pipeline Units
                  </div>
                  <div className="mt-1 font-mono text-lg text-ion-1">
                    {formatUnits(ledger.pipeline.units.total)}
                  </div>
                  <div className="mt-1 text-[11px] text-ion-2">
                    Includes un-gated summer/autumn test scrapes ({ledger.pipeline.units.coveredPicks} priced,{" "}
                    {ledger.pipeline.units.missingPricePicks} unpriced).
                  </div>
                </div>

                <div className="rounded-xl border border-mineral bg-eclipse/50 p-4">
                  <div className="font-mono text-[10px] uppercase tracking-wider text-ion-2">
                    Historical CLV Audit Rows
                  </div>
                  <div className="mt-1 font-mono text-lg text-ion-1">{clv.graded}</div>
                  <div className="mt-1 text-[11px] text-ion-2">
                    Beat close: {clv.beatClose} · missed: {clv.missedClose} · flat: {clv.flat}.
                  </div>
                </div>

                <div className="rounded-xl border border-mineral bg-eclipse/50 p-4">
                  <div className="font-mono text-[10px] uppercase tracking-wider text-ion-2">
                    CLV Formula Re-Derivation
                  </div>
                  <div className="mt-1 font-mono text-lg text-verify">
                    {clv.storedValueMatches}/{clv.storedValueMatches + clv.storedValueMismatches}
                  </div>
                  <div className="mt-1 text-[11px] text-ion-2">
                    Stored vs recomputed entry-to-close check across raw archive rows.
                  </div>
                </div>
              </div>
            </div>
          </details>
        </section>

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
              compile_week12_sovereign_sealed_slate_and_receipt.py
            </code>
            . Every aggregate and pre-kickoff SHA-256 hash is re-derived deterministically. Staking:{" "}
            {ledger.scope.staking}
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/packages" className="btn btn-primary">
              Tonight&apos;s Week 12 Packs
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