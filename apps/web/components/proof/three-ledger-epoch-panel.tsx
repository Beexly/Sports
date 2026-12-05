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
            Separate Audit Ledgers · Updated {epochs.epochCutDate}
          </p>
          <h2
            id="three-ledger-heading"
            className="mt-2 font-display text-2xl uppercase tracking-tight text-ion-white text-balance sm:text-3xl"
          >
            Three Separate Ledgers: Live Picks Never Mix With Research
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
        Historical research holdouts, filter studies, and live pre-kickoff member releases stay
        strictly separated. Only active member-era releases count toward our live public record;
        pre-cutover research archives remain optional in the collapsed audit drawer below.
      </p>

      <div className="mt-6">
        {/* Ledger 3: Only the active member era stays visible on the main /record surface */}
        <article
          className="min-w-0 rounded border border-verify/40 bg-eclipse/60 p-5 sm:p-6"
          data-testid="ledger-3-epoch2-active"
        >
          <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-verify">
            Ledger 3 · Active Member Era ({l3.cutoverDate})
          </div>
          <h3 className="mt-2 font-display text-xl uppercase tracking-tight text-ion-white">
            Live Pre-Kickoff Sealed Picks
          </h3>
          <div className="mt-3 font-display text-3xl tabular-nums tracking-tight text-verify">
            {l3.thanksgivingSettledWlp} ({l3.thanksgivingNetUnitsDisplay})
          </div>
          <p className="mt-2 max-w-3xl text-xs leading-relaxed text-ion-2">
            Active top-tier scope ({l3.tierALeagues.join(", ")}). Every official pick is digitally
            time-stamped and locked before kickoff - so nothing can ever be edited, deleted, or
            faked after a game starts.
          </p>
          <div className="mt-3 border-t border-mineral pt-3 font-mono text-[11px] text-verify">
            {l3.preKickoffVerifiedReceipts.toLocaleString("en-US")} pre-kickoff receipts confirmed
          </div>
        </article>
      </div>

      {/* Collapsed Research Archive & Technical Proof Details */}
      <details
        className="mt-6 rounded-xl border border-mineral bg-obsidian/60 p-4"
        data-testid="three-ledger-technical-proof"
      >
        <summary className="flex cursor-pointer list-none items-center justify-between gap-3 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-ion-1 hover:text-verify">
          <span>Inspect Historical Research Archive &amp; Cryptographic Proof (Optional)</span>
          <span className="rounded border border-mineral bg-eclipse px-2.5 py-0.5 text-[10px] text-ion-2">
            Expand
          </span>
        </summary>
        <div className="mt-4 grid gap-4 border-t border-mineral pt-4 lg:grid-cols-2">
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
              sides preserved read-only for transparency. Excluded from active member release
              grading.
            </p>
            <div className="mt-3 border-t border-mineral pt-3 font-mono text-[11px] text-ion-2">
              Status: Archived read-only before active cutover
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
              Non-live historical study. Testing our stricter release rules across{" "}
              {l2.evaluatedCandidates.toLocaleString("en-US")} archived candidates passed{" "}
              {l2.approvedCandidates} plays and filtered out{" "}
              {l2.filteredOutTotal.toLocaleString("en-US")} ({l2.filteredOutLosses} historical losses
              avoided). Never merged into live counts.
            </p>
            <div className="mt-3 border-t border-mineral pt-3 font-mono text-[11px] text-ion-2">
              Separate Sport Review · Never Mixed Into Member Results
            </div>
          </article>
        </div>
        <div className="mt-4 grid gap-4 border-t border-mineral pt-4 font-mono text-[11px] text-ion-2 lg:grid-cols-3">
          <div className="space-y-1">
            <div className="text-ion-white">Ledger 1 Technical Metrics</div>
            <div>
              Brier {l1.brierScore.toFixed(4)} · ECE {l1.calibrationEce.toFixed(4)}
            </div>
            <div className="truncate" translate="no">
              Archive SHA-256: {l1.immutableArchiveSha256}
            </div>
          </div>
          <div className="space-y-1">
            <div className="text-ion-white">Ledger 2 Disclosure Tag</div>
            <div className="break-all" translate="no">
              {l2.disclosureLabel}
            </div>
            <div>
              Promotion Status: <span translate="no">{l2.promotionStatus}</span>
            </div>
          </div>
          <div className="space-y-1">
            <div className="text-ion-white">Ledger 3 Merkle &amp; OTS Tree</div>
            <div className="truncate" translate="no">
              Merkle Root: {l3.merkleRootSha256}
            </div>
            <div>Sealed Leaves: {l3.merkleLeafCount}</div>
            <div className="truncate" translate="no">
              OpenTimestamps ({l3.openTimestamps.status}): {l3.openTimestamps.otsHeaderMagicHex}
            </div>
          </div>
        </div>
      </details>
    </section>
  );
}
