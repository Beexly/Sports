/**
 * Per-Source Reliability (Pillar D - Empirical-Bayes SignalLedgerEvent Roll-Up)
 *
 * Computes per-source reliability from settled `SignalLedgerEvent` records when
 * supplied, or returns `INSUFFICIENT_DATA` (`sampleSize: 0`) when no ledger events
 * are passed (preserving backwards compatibility with callers before `feat/ledger`
 * supplies runtime rows).
 *
 * IMPORTANT: This function NEVER auto-applies trust-level changes and NEVER writes
 * to the database. The founder reviews every `SourceReliabilityReport` and decides
 * whether to promote or demote a source's `trustLevel` in the `GameSignal` registry.
 */

export type SourceReliabilityVerdict =
  | "INSUFFICIENT_DATA" // < minSample settled events for this source
  | "NO_EDGE" // sample adequate, |CLV| within flat band and shrunk hitRate near breakeven
  | "MARGINAL" // positive CLV or hitRate lift, but z-score < 1.645
  | "TRUSTED" // consistent positive CLV & shrunk hitRate above breakeven
  | "DEMOTE"; // consistent negative CLV or shrunk hitRate materially below breakeven

export interface SignalLedgerEvent {
  readonly sourceName: string;
  readonly settled: boolean;
  readonly outcome?: "WON" | "LOST" | "PUSH";
  /** Closing line value in basis points (positive = beat closing line). */
  readonly clvBps?: number | null;
  /** De-vigged breakeven probability at bet placement (defaults to 0.5238 for -110). */
  readonly breakevenProb?: number;
}

export interface SourceReliabilityReport {
  sourceName: string;
  verdict: SourceReliabilityVerdict;
  sampleSize: number;
  hitRate: number | null;
  /** 0.0-1.0; null = no recommendation. NEVER auto-applied - founder decides. */
  recommendedTrustLevel: number | null;
  reason: string;
  meanClvBps?: number | null;
  shrunkHitRate?: number | null;
  zScoreVsBreakeven?: number | null;
}

const DEFAULT_MIN_SAMPLE = 20;
const EB_PSEUDOCOUNT = 24;
const DEFAULT_BREAKEVEN = 110 / 210; // ~0.52381

/**
 * Compute per-source reliability by rolling up settled SignalLedgerEvent outcomes.
 *
 * When `events` is omitted or has zero settled non-push rows for `sourceName`,
 * returns `INSUFFICIENT_DATA` with `sampleSize: 0`, `hitRate: null`,
 * `recommendedTrustLevel: null`.
 */
export async function computeSourceReliability(
  sourceName: string,
  events?: readonly SignalLedgerEvent[],
  minSample: number = DEFAULT_MIN_SAMPLE,
): Promise<SourceReliabilityReport> {
  if (!events || events.length === 0) {
    return {
      sourceName,
      verdict: "INSUFFICIENT_DATA",
      sampleSize: 0,
      hitRate: null,
      recommendedTrustLevel: null,
      reason:
        "No SignalLedgerEvent rows supplied (feat/ledger cohort empty or not provided). No source-level grading possible.",
    };
  }

  const target = sourceName.trim().toLowerCase();
  const graded = events.filter(
    (e) =>
      e.settled &&
      e.sourceName.trim().toLowerCase() === target &&
      (e.outcome === "WON" || e.outcome === "LOST"),
  );

  const n = graded.length;
  if (n === 0) {
    return {
      sourceName,
      verdict: "INSUFFICIENT_DATA",
      sampleSize: 0,
      hitRate: null,
      recommendedTrustLevel: null,
      reason: `Zero settled non-push SignalLedgerEvent rows found for source '${sourceName}'.`,
    };
  }

  const wins = graded.filter((e) => e.outcome === "WON").length;
  const rawHitRate = wins / n;
  const avgBreakeven =
    graded.reduce((acc, e) => acc + (e.breakevenProb ?? DEFAULT_BREAKEVEN), 0) / n;
  const shrunkHitRate =
    (wins + EB_PSEUDOCOUNT * avgBreakeven) / (n + EB_PSEUDOCOUNT);

  const clvVals = graded
    .map((e) => e.clvBps)
    .filter((v): v is number => typeof v === "number" && Number.isFinite(v));
  const meanClvBps =
    clvVals.length > 0 ? clvVals.reduce((a, b) => a + b, 0) / clvVals.length : 0;

  const se = Math.sqrt(Math.max(1e-9, avgBreakeven * (1 - avgBreakeven)) / n);
  const zScore = (rawHitRate - avgBreakeven) / se;

  if (n < Math.max(1, minSample)) {
    return {
      sourceName,
      verdict: "INSUFFICIENT_DATA",
      sampleSize: n,
      hitRate: Number(rawHitRate.toFixed(4)),
      recommendedTrustLevel: null,
      meanClvBps: Number(meanClvBps.toFixed(2)),
      shrunkHitRate: Number(shrunkHitRate.toFixed(4)),
      zScoreVsBreakeven: Number(zScore.toFixed(3)),
      reason: `Settled SignalLedgerEvent sample (${n}) below minSample (${minSample}); holding recommendation.`,
    };
  }

  let verdict: SourceReliabilityVerdict;
  let recommendedTrustLevel: number;
  if (shrunkHitRate >= avgBreakeven + 0.02 && meanClvBps >= 25 && zScore >= 1.645) {
    verdict = "TRUSTED";
    recommendedTrustLevel = Number(
      Math.min(0.95, 0.7 + (shrunkHitRate - avgBreakeven) * 3.0).toFixed(3),
    );
  } else if (shrunkHitRate <= avgBreakeven - 0.02 || meanClvBps <= -35 || zScore <= -1.645) {
    verdict = "DEMOTE";
    recommendedTrustLevel = Number(
      Math.max(0.1, 0.4 + (shrunkHitRate - avgBreakeven) * 3.0).toFixed(3),
    );
  } else if (shrunkHitRate > avgBreakeven + 0.005 || meanClvBps >= 10) {
    verdict = "MARGINAL";
    recommendedTrustLevel = 0.6;
  } else {
    verdict = "NO_EDGE";
    recommendedTrustLevel = 0.5;
  }

  return {
    sourceName,
    verdict,
    sampleSize: n,
    hitRate: Number(rawHitRate.toFixed(4)),
    recommendedTrustLevel,
    meanClvBps: Number(meanClvBps.toFixed(2)),
    shrunkHitRate: Number(shrunkHitRate.toFixed(4)),
    zScoreVsBreakeven: Number(zScore.toFixed(3)),
    reason: `Graded ${n} settled SignalLedgerEvent rows: hitRate=${(rawHitRate * 100).toFixed(1)}%, shrunk=${(shrunkHitRate * 100).toFixed(1)}%, meanCLV=${meanClvBps.toFixed(1)}bps, z=${zScore.toFixed(2)} (founder review required).`,
  };
}
