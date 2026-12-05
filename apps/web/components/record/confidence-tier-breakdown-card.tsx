import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { VerifiedLedger } from "@/lib/ledger/verified-ledger-view";
import {
  summarizeConfidenceTierCalibrationArtifact,
  type ConfidenceTierAuditSummary,
  type ConfidenceTierRecord,
} from "@/lib/ledger/verify-math";

export interface ConfidenceTierBreakdownCardProps {
  readonly ledger: VerifiedLedger;
  readonly tierRecords?: readonly ConfidenceTierRecord[];
  readonly auditSummary?: ConfidenceTierAuditSummary;
}

const AUDIT_ARTIFACT_REL = "data/calibration/confidence_tier_lock_2026.json";

function loadDefaultAuditSummary(): ConfidenceTierAuditSummary {
  const candidates = [
    resolve(process.cwd(), AUDIT_ARTIFACT_REL),
    resolve(process.cwd(), "../../", AUDIT_ARTIFACT_REL),
  ];
  for (const candidate of candidates) {
    try {
      if (!existsSync(candidate)) continue;
      const rawText = readFileSync(candidate, "utf8");
      if (!rawText.trim()) continue;
      return summarizeConfidenceTierCalibrationArtifact(JSON.parse(rawText));
    } catch {
      // Gracefully fall back if artifact is absent or unreadable
    }
  }
  return summarizeConfidenceTierCalibrationArtifact(null);
}

interface DisplayTierRow {
  readonly label: string;
  readonly count: number;
  readonly wins: number | null;
  readonly losses: number | null;
  readonly pushes: number | null;
  readonly decided: number | null;
  readonly units: number | null;
  readonly pricedPicks: number | null;
  readonly observedWinRate: number | null;
  readonly isHighTier: boolean;
}

function buildDisplayRows(
  ledger: VerifiedLedger,
  tierRecords?: readonly ConfidenceTierRecord[],
): DisplayTierRow[] {
  const gateUnlocked = ledger.official.gate.unlocked;
  if (tierRecords && tierRecords.length > 0) {
    return tierRecords.map((rec) => ({
      label: rec.label,
      count: rec.count,
      wins: rec.wins,
      losses: rec.losses,
      pushes: rec.pushes,
      decided: rec.decided,
      units: rec.units,
      pricedPicks: rec.pricedPicks,
      observedWinRate: gateUnlocked && rec.decided >= 15 ? rec.observedWinRate : null,
      isHighTier: rec.min >= 80,
    }));
  }

  return ledger.official.confidenceBuckets.map((bucket) => ({
    label: bucket.label,
    count: bucket.count,
    wins: null,
    losses: null,
    pushes: null,
    decided: null,
    units: null,
    pricedPicks: null,
    observedWinRate: null,
    isHighTier: bucket.min >= 80,
  }));
}

function formatSignedUnits(units: number): string {
  const sign = units >= 0 ? "+" : "";
  return `${sign}${units.toFixed(2)}u`;
}

export function ConfidenceTierBreakdownCard({
  ledger,
  tierRecords,
  auditSummary,
}: ConfidenceTierBreakdownCardProps): JSX.Element {
  const summary = auditSummary ?? loadDefaultAuditSummary();
  const gate = ledger.official.gate;
  const rows = buildDisplayRows(ledger, tierRecords);
  const maxCount = Math.max(1, ...rows.map((r) => r.count));

  return (
    <section
      className="mt-10 surface-card p-6 sm:p-8"
      data-testid="confidence-tier-breakdown-card"
      aria-labelledby="confidence-tier-breakdown-heading"
    >
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-verify">
            Conviction Tiers
          </p>
          <h2
            id="confidence-tier-breakdown-heading"
            className="mt-2 font-display text-2xl uppercase tracking-tight text-ion-white sm:text-3xl"
          >
            Confidence Tier Breakdown
          </h2>
        </div>

        <span
          data-testid="confidence-tier-status-pill"
          className={`rounded-full border px-3.5 py-1 font-mono text-xs font-semibold ${
            gate.unlocked && !summary.highTierCappedBelow80
              ? "border-verify/40 bg-verify/10 text-verify"
              : "border-caution/40 bg-caution/10 text-caution"
          }`}
        >
          {gate.unlocked
            ? "200-Play Milestone Active"
            : `Tracking toward ${gate.target}-play milestone`}
        </span>
      </div>

      {/* Tier Ladder */}
      <div className="mt-6 space-y-3" data-testid="confidence-tier-rows">
        {rows.map((row) => {
          const barPct = Math.round((row.count / maxCount) * 100);
          const tierCapped = row.isHighTier && summary.highTierCappedBelow80;

          let statusText = `Tracking toward ${gate.target}-play milestone`;
          if (!gate.unlocked) {
            statusText = `Tracking toward ${gate.target}-play milestone`;
          } else if (tierCapped && gate.unlocked) {
            statusText = "High tiers earned by market sample";
          } else if (gate.unlocked && row.observedWinRate !== null) {
            statusText = `${(row.observedWinRate * 100).toFixed(1)}% hit rate`;
          } else if (gate.unlocked) {
            statusText = "Sample under 15 plays";
          }

          return (
            <div
              key={row.label}
              data-testid={`confidence-tier-row-${row.label}`}
              className="rounded-xl border border-mineral bg-obsidian/70 p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-sm font-semibold text-ion-white">
                    {row.label}/100
                  </span>
                  <span className="rounded border border-mineral bg-eclipse px-2.5 py-0.5 font-mono text-xs tabular-nums text-ion-1">
                    n={row.count.toLocaleString("en-US")}
                  </span>
                  {row.wins !== null && row.losses !== null && row.pushes !== null ? (
                    <span className="font-mono text-xs tabular-nums text-ion-2">
                      {row.wins}-{row.losses}-{row.pushes}
                      {row.units !== null && row.pricedPicks !== null && row.pricedPicks > 0
                        ? ` (${formatSignedUnits(row.units)})`
                        : ""}
                    </span>
                  ) : null}
                </div>

                <span
                  className={`font-mono text-xs ${
                    tierCapped
                      ? "text-caution"
                      : gate.unlocked && row.observedWinRate !== null
                        ? "text-verify"
                        : "text-ion-2"
                  }`}
                >
                  {statusText}
                </span>
              </div>

              <div className="mt-2.5 h-2 w-full overflow-hidden rounded-full border border-mineral bg-eclipse">
                <div
                  className={`h-full rounded-full ${
                    tierCapped ? "bg-caution/70" : "bg-verify/75"
                  }`}
                  style={{ width: `${barPct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Plain-English Explanation */}
      <div
        className="mt-6 rounded-xl border border-mineral bg-eclipse/80 p-5 sm:p-6"
        data-testid="why-confidence-matches-outcomes"
      >
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="font-display text-xl uppercase tracking-tight text-ion-white">
            Why Confidence Scores Match Real Outcomes
          </h3>
          <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-verify">
            Tracked by market
          </span>
        </div>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ion-1">
          {summary.plainEnglishExplanation}
        </p>
      </div>

      {/* Collapsed Market Audit Details */}
      <details
        className="mt-5 rounded-xl border border-mineral bg-obsidian/60 p-4"
        data-testid="confidence-tier-audit-details"
      >
        <summary className="flex cursor-pointer list-none items-center justify-between gap-3 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-ion-1 hover:text-verify">
          <span>How Tiers Are Checked</span>
          <span className="rounded border border-mineral bg-eclipse px-2.5 py-0.5 text-[10px] text-ion-2">
            View Market Breakdown
          </span>
        </summary>

        <div className="mt-4 space-y-4 border-t border-mineral pt-4">
          <p className="max-w-3xl text-xs leading-relaxed text-ion-2">
            Each sport market is tracked in its own bucket with a minimum{" "}
            {summary.minBucketSample.toLocaleString("en-US")}-play sample requirement before any
            80/100+ tier badge opens. Across{" "}
            {summary.totalAuditedPlays.toLocaleString("en-US")} audited plays, caps stay active
            whenever a bucket has not earned its upper tier out of sample.
          </p>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {summary.markets.map((mkt) => (
              <div
                key={mkt.key}
                className="rounded-lg border border-mineral bg-eclipse/60 p-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-ion-white">
                    {mkt.label}
                  </span>
                  <span className="font-mono text-[11px] tabular-nums text-ion-2">
                    n={mkt.settledCount.toLocaleString("en-US")}
                  </span>
                </div>
                <div className="mt-1.5 font-mono text-sm tabular-nums text-caution">
                  Max tier {mkt.maxCertifiedTierInt}/100
                </div>
                <p className="mt-1 text-[11px] leading-relaxed text-ion-2">
                  {mkt.statusSummary}
                </p>
              </div>
            ))}
          </div>
        </div>
      </details>
    </section>
  );
}
