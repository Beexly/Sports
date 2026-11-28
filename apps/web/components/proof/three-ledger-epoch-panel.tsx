import Link from "next/link";
import type { ThreeLedgerEpochsPayload } from "@/lib/proof/three-ledger-epochs";

export interface ThreeLedgerEpochPanelProps {
  readonly epochs: ThreeLedgerEpochsPayload;
}

export function ThreeLedgerEpochPanel({ epochs }: ThreeLedgerEpochPanelProps): JSX.Element {
  const l1 = epochs.ledger1PreTurnaroundArchive;
  const l2 = epochs.ledger2WalkForwardCounterfactual;
  const l3 = epochs.ledger3Sniper5Epoch2Active;

  return (
    <section
      className="mt-10 surface-card p-6 sm:p-8"
      data-testid="three-ledger-epoch-architecture"
      aria-labelledby="three-ledger-heading"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <div className="min-w-0">
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-ion-2">
            Versioned Release Accounting · Epoch Cut {epochs.epochCutDate}
          </p>
          <h2
            id="three-ledger-heading"
            className="mt-2 font-display text-2xl uppercase tracking-tight text-ion-white text-balance sm:text-3xl"
          >
            Three-Ledger Epoch Disclosure &amp; OpenTimestamps Proof
          </h2>
        </div>
        <Link
          href="/api/proof/epochs"
          className="rounded border border-mineral bg-eclipse px-3 py-1.5 font-mono text-[11px] text-verify transition-colors hover:border-verify/60 hover:text-ion-white focus-visible:ring-2 focus-visible:ring-verify"
        >
          Inspect JSON Proof
        </Link>
      </div>

      <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ion-1">
        Historical research holdouts, retrospective gate studies, and live pre-kickoff member
        releases stay in three strictly separate ledgers. Retrospective filter results never blend
        into our live member record.
      </p>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        {/* Ledger 1 */}
        <article
          className="min-w-0 rounded border border-mineral bg-eclipse/60 p-5"
          data-testid="ledger-1-archive"
        >
          <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            Ledger 1 · Read-Only Historical Holdout
          </div>
          <h3 className="mt-2 font-display text-xl uppercase tracking-tight text-ion-white">
            Pre-Turnaround Archive
          </h3>
          <div className="mt-3 font-display text-3xl tabular-nums tracking-tight text-ion-white">
            {l1.wlpDisplay}
          </div>
          <p className="mt-2 text-xs leading-relaxed text-ion-2">
            {l1.settledCount.toLocaleString("en-US")} paired post-Nov&nbsp;10 multi-sport holdout
            sides preserved read-only (Brier {l1.brierScore.toFixed(4)} · ECE{" "}
            {l1.calibrationEce.toFixed(4)}). Excluded from active Sniper&nbsp;5 release grading.
          </p>
          <div className="mt-3 border-t border-mineral pt-3 font-mono text-[11px] text-ion-2">
            Archive SHA-256:{" "}
            <span className="break-all text-ion-1" translate="no">
              {l1.immutableArchiveSha256.slice(0, 16)}…
            </span>
          </div>
        </article>

        {/* Ledger 2 */}
        <article
          className="min-w-0 rounded border border-mineral bg-eclipse/60 p-5"
          data-testid="ledger-2-counterfactual"
        >
          <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            Ledger 2 · Non-Live Gate Study
          </div>
          <h3 className="mt-2 font-display text-xl uppercase tracking-tight text-ion-white">
            Walk-Forward Filter Audit
          </h3>
          <div className="mt-3 font-display text-3xl tabular-nums tracking-tight text-ion-1">
            {l2.approvedCandidates} of {l2.evaluatedCandidates.toLocaleString("en-US")} Passed
          </div>
          <p className="mt-2 text-xs leading-relaxed text-ion-2">
            Labeled <span translate="no">{l2.disclosureLabel}</span>. Applying our tighter release
            gate across the {l2.evaluatedCandidates.toLocaleString("en-US")} archived candidates
            passed {l2.approvedCandidates} plays and filtered out{" "}
            {l2.filteredOutTotal.toLocaleString("en-US")} ({l2.filteredOutLosses} historical losses
            avoided). Never merged into live W-L-P counts.
          </p>
          <div className="mt-3 border-t border-mineral pt-3 font-mono text-[11px] text-ion-2">
            Promotion Status: <span translate="no">{l2.promotionStatus}</span> · Separate Sport
            Calibration
          </div>
        </article>

        {/* Ledger 3 */}
        <article
          className="min-w-0 rounded border border-verify/40 bg-eclipse/60 p-5"
          data-testid="ledger-3-epoch2-active"
        >
          <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-verify">
            Ledger 3 · Active Sniper 5 Era ({l3.cutoverDate})
          </div>
          <h3 className="mt-2 font-display text-xl uppercase tracking-tight text-ion-white">
            Pre-Kickoff Merkle &amp; OTS Tree
          </h3>
          <div className="mt-3 font-display text-3xl tabular-nums tracking-tight text-verify">
            {l3.thanksgivingSettledWlp} ({l3.thanksgivingNetUnitsDisplay})
          </div>
          <p className="mt-2 text-xs leading-relaxed text-ion-2">
            Active Tier&nbsp;A scope ({l3.tierALeagues.join(", ")}) requires a pre-kickoff SHA-256
            Merkle commitment and closing-line receipt ({l3.merkleLeafCount} sealed leaves).
          </p>
          <div className="mt-3 space-y-1 border-t border-mineral pt-3 font-mono text-[11px] text-ion-2">
            <div className="truncate">
              Merkle Root:{" "}
              <span className="text-verify" translate="no">
                {l3.merkleRootSha256.slice(0, 20)}…
              </span>
            </div>
            <div className="truncate">
              OTS Commitment:{" "}
              <span className="text-ion-1" translate="no">
                {l3.openTimestamps.status} ({l3.openTimestamps.otsHeaderMagicHex.slice(0, 18)}…)
              </span>
            </div>
          </div>
        </article>
      </div>
    </section>
  );
}
