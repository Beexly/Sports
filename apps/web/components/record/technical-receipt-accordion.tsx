import type { VerifiedLedger } from "@/lib/ledger/verified-ledger-view";

export interface TechnicalReceiptAccordionProps {
  readonly ledger: VerifiedLedger;
  readonly week12ReceiptSha256?: string | null;
  readonly week12PrimaryMatchup?: string | null;
}

export function TechnicalReceiptAccordion({
  ledger,
  week12ReceiptSha256,
  week12PrimaryMatchup,
}: TechnicalReceiptAccordionProps): JSX.Element {
  return (
    <details
      className="mt-10 surface-card p-6 sm:p-8"
      data-testid="technical-receipt-accordion"
    >
      <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-display text-xl uppercase tracking-tight text-ion-white hover:text-verify">
        <span>Verify Pre-Kickoff Receipt (Technical Proof)</span>
        <span className="rounded border border-mineral bg-obsidian px-3 py-1 font-mono text-[11px] uppercase tracking-[0.14em] text-ion-1">
          Expand Technical Details
        </span>
      </summary>

      <div className="mt-6 space-y-6 border-t border-mineral pt-6">
        <p className="max-w-3xl text-xs leading-relaxed text-ion-2">
          {ledger.scope.commitments} Read-only database verification can be re-derived locally with{" "}
          <code className="rounded bg-obsidian px-1.5 py-0.5 font-mono text-verify">
            npm run verify:ledger
          </code>
          .
        </p>

        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
            <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
              Frozen Receipts
            </div>
            <div className="mt-1.5 font-display text-3xl tabular-nums text-ion-white">
              {ledger.commitments.receipts.toLocaleString("en-US")}
            </div>
            <div className="mt-1 text-xs text-ion-2">
              Canonical payload hashes stored in pick_proof_receipts.
            </div>
          </div>

          <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
            <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
              Hash Re-Derived
            </div>
            <div className="mt-1.5 font-display text-3xl tabular-nums text-ion-white">
              {ledger.commitments.hashVerified.toLocaleString("en-US")}
            </div>
            <div className="mt-1 text-xs text-ion-2">
              SHA-256 Merkle leaf hash recomputed and matched.
            </div>
          </div>

          <div className="rounded-xl border border-mineral bg-obsidian/70 p-4">
            <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
              Pre-Kickoff Verified
            </div>
            <div className="mt-1.5 font-display text-3xl tabular-nums text-verify">
              {ledger.commitments.fullyVerified.toLocaleString("en-US")}
            </div>
            <div className="mt-1 text-xs text-ion-2">
              Hash matched and timestamp precedes official kickoff.
            </div>
          </div>
        </div>

        {week12ReceiptSha256 ? (
          <div className="rounded-xl border border-mineral bg-obsidian/70 p-4 font-mono text-xs text-ion-2">
            <div className="text-[10px] uppercase tracking-[0.16em] text-verify">
              Week 12 Execution Receipt ({week12PrimaryMatchup ?? "Sunday Main"})
            </div>
            <div className="mt-1 break-all text-ion-1" translate="no">
              PRE-KICKOFF SHA-256: {week12ReceiptSha256}
            </div>
          </div>
        ) : null}

        {ledger.commitments.samples.length > 0 ? (
          <div>
            <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
              Sample Pick Receipts (contentHash / frozenAt)
            </div>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {ledger.commitments.samples.slice(0, 4).map((sample) => (
                <div
                  key={sample.pickId}
                  className="rounded-lg border border-mineral bg-obsidian/60 p-3 font-mono text-[11px] text-ion-2"
                >
                  <div className="text-ion-white">pickId: {sample.pickId}</div>
                  <div className="mt-1 truncate" translate="no">
                    contentHash: {sample.contentHash}
                  </div>
                  <div className="mt-1">
                    frozenAt: {sample.frozenAt ?? "n/a"} | kickoff: {sample.kickoff ?? "n/a"}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ) : null}

        {ledger.commitments.slateCommitments.length > 0 ? (
          <div>
            <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
              Recent Slate Merkle Commitments
            </div>
            <div className="mt-3 space-y-2">
              {ledger.commitments.slateCommitments.slice(0, 5).map((slate, idx) => (
                <div
                  key={`${slate.slateKey ?? "slate"}-${idx}`}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-mineral bg-obsidian/60 px-3 py-2 font-mono text-[11px] text-ion-2"
                >
                  <span className="text-ion-white">{slate.slateKey ?? "Slate"}</span>
                  <span className="truncate" translate="no">
                    root: {slate.root ?? "n/a"} ({slate.count ?? 0} leaves)
                  </span>
                </div>
              ))}
            </div>
          </div>
        ) : null}
      </div>
    </details>
  );
}
