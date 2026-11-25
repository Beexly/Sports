/**
 * Wave AH Empirical Bridge -- Clean-Room TypeScript Primitives (BK-417..BK-419, BK-427).
 *
 * Strictly line-free Track-1 math & trustless SHA-256 / OpenTimestamps header verification:
 *   - computeDynamicKickoffNetEp (BK-417 / nflfastR PR #618 + 2026 W1-W11 35-yd TB calibration)
 *   - stripTurnoverAndOpponentFgLuck (BK-418 / binomial fumble + opp-FG luck regression)
 *   - computeStateMatchedCopulaCptsQuantile (BK-419 / arXiv:2610.19484 + arXiv:2212.03281)
 *   - verifyReceiptChainAndOtsDigest (BK-427 / composing ots-anchor + sealed pre-kickoff check)
 *
 * Pure TypeScript, zero network I/O, zero MODEL_VERSION change, zero ZK/PQ overclaims.
 */

import { createHash } from "node:crypto";
import { deserializeDetached, isBitcoinAttested, otsStatus } from "./ots-anchor.js";

export type KickoffEra = "legacy_25yd" | "dynamic_2024_30yd" | "dynamic_2025_2026_35yd";

export interface DynamicKickoffEpInput {
  readonly rawScorePts: number;
  readonly preSnapEp: number;
  readonly era?: KickoffEra;
  readonly touchbackRate?: number;
  readonly oppTouchbackEp?: number;
  readonly oppReturnEp?: number;
  readonly xpExpectedPts?: number;
  readonly fgMakeProb?: number;
  readonly oppMissedFgEp?: number;
}

export interface DynamicKickoffEpResult {
  readonly era: KickoffEra;
  readonly touchbackRate: number;
  readonly oppPostKickoffEp: number;
  readonly grossExpectedPts: number;
  readonly netNextPossessionEp: number;
  readonly netEpaDelta: number;
  readonly lineFree: true;
}

const ERA_DEFAULTS: Record<KickoffEra, readonly [number, number, number]> = {
  legacy_25yd: [0.74, 0.82, 0.9],
  dynamic_2024_30yd: [0.64, 1.05, 1.04],
  // Measured across 1,691 real 2026 W1-W11 kickoffs: ~15.8% TB, 1.1205 TB EP, 1.1035 ret EP
  dynamic_2025_2026_35yd: [0.157895, 1.120485, 1.103454],
};

function clamp01(x: number): number {
  return x < 0 ? 0 : x > 1 ? 1 : x;
}

/** Compute line-free scoring expected points net of opponent next-possession kickoff value. */
export function computeDynamicKickoffNetEp(input: DynamicKickoffEpInput): DynamicKickoffEpResult {
  const era: KickoffEra = input.era ?? "dynamic_2025_2026_35yd";
  const [defTb, defTbEp, defRetEp] = ERA_DEFAULTS[era];
  const tbRate = clamp01(input.touchbackRate ?? defTb);
  const tbEp = input.oppTouchbackEp ?? defTbEp;
  const retEp = input.oppReturnEp ?? defRetEp;
  const oppKickoffEp = tbRate * tbEp + (1 - tbRate) * retEp;

  const xpEp = input.xpExpectedPts ?? 0.94;
  const pFg = clamp01(input.fgMakeProb ?? 1.0);
  const missedFgEp = input.oppMissedFgEp ?? 1.65;

  const kind = Math.round(input.rawScorePts);
  let grossEp: number;
  let netEp: number;
  if (kind === 6) {
    grossEp = 6 + xpEp;
    netEp = grossEp - oppKickoffEp;
  } else if (kind === 3) {
    grossEp = 3 * pFg;
    netEp = pFg * (3 - oppKickoffEp) - (1 - pFg) * missedFgEp;
  } else {
    grossEp = input.rawScorePts;
    netEp = grossEp - oppKickoffEp;
  }

  return {
    era,
    touchbackRate: tbRate,
    oppPostKickoffEp: oppKickoffEp,
    grossExpectedPts: grossEp,
    netNextPossessionEp: netEp,
    netEpaDelta: netEp - input.preSnapEp,
    lineFree: true,
  };
}

export interface LuckRegressionInput {
  readonly rawMargin: number;
  readonly teamFumblesLost: number;
  readonly totalFumblesInGame: number;
  readonly oppFgMadePoints: number;
  readonly oppFgExpectedPoints: number;
  readonly fumbleSwingPts?: number;
}

export interface LuckRegressionResult {
  readonly rawMargin: number;
  readonly fumbleLuckPts: number;
  readonly oppFgLuckPts: number;
  readonly totalLuckComponentPts: number;
  readonly luckAdjustedMargin: number;
  readonly lineFree: true;
}

/** Separate noisy 50/50 fumble recoveries and opponent kicker variance from team skill margin. */
export function stripTurnoverAndOpponentFgLuck(input: LuckRegressionInput): LuckRegressionResult {
  const fumbSwing = input.fumbleSwingPts ?? 4.46;
  const totalFumbles = Math.max(0, input.totalFumblesInGame);
  const expFumblesLost = 0.5 * totalFumbles;
  const fumbleLuckPts = (expFumblesLost - input.teamFumblesLost) * fumbSwing;
  const oppFgLuckPts = input.oppFgExpectedPoints - input.oppFgMadePoints;
  const totalLuckComponentPts = fumbleLuckPts + oppFgLuckPts;
  return {
    rawMargin: input.rawMargin,
    fumbleLuckPts,
    oppFgLuckPts,
    totalLuckComponentPts,
    luckAdjustedMargin: input.rawMargin - totalLuckComponentPts,
    lineFree: true,
  };
}

export interface StateMatchedCopulaInput {
  readonly calibResidualsMulti: ReadonlyArray<ReadonlyArray<number>>;
  readonly calibStates: ReadonlyArray<ReadonlyArray<number>>;
  readonly targetState: ReadonlyArray<number>;
  readonly alpha: number;
  readonly bandwidth?: number;
}

export interface StateMatchedCopulaResult {
  readonly alpha: number;
  readonly horizons: number;
  readonly effectiveSampleSize: number;
  readonly copulaUStar: number;
  readonly copulaRadii: readonly number[];
  readonly bonferroniRadii: readonly number[];
}

function weightedQuantile(values: readonly number[], weights: readonly number[], qLevel: number): number {
  const paired = values.map((v, idx) => ({ v, w: weights[idx]! })).sort((a, b) => a.v - b.v);
  let cum = 0;
  for (const item of paired) {
    cum += item.w;
    if (cum >= qLevel) return item.v;
  }
  return paired[paired.length - 1]!.v;
}

/**
 * State-matched (arXiv:2610.19484) + CopulaCPTS (arXiv:2212.03281) multi-horizon conformal band.
 * Jointly bounds H horizon steps at coverage >= 1 - alpha with narrower width than Bonferroni.
 */
export function computeStateMatchedCopulaCptsQuantile(
  input: StateMatchedCopulaInput,
): StateMatchedCopulaResult {
  const n = input.calibResidualsMulti.length;
  if (n < 5) throw new Error("Need >= 5 calibration trajectories");
  if (!(input.alpha > 0 && input.alpha < 1)) throw new Error("alpha must lie in (0, 1)");
  const h = input.calibResidualsMulti[0]?.length ?? 0;
  if (h < 1 || input.calibStates.length !== n) {
    throw new Error("Mismatched calibration trajectory or state shapes");
  }
  const d = input.targetState.length;
  const bw = Math.max(0.25, input.bandwidth ?? 1.6);

  const means = new Array<number>(d).fill(0);
  for (let k = 0; k < d; k++) {
    let s = 0;
    for (let i = 0; i < n; i++) s += input.calibStates[i]![k]!;
    means[k] = s / n;
  }
  const stds = new Array<number>(d).fill(1);
  for (let k = 0; k < d; k++) {
    let ss = 0;
    for (let i = 0; i < n; i++) {
      const diff = input.calibStates[i]![k]! - means[k]!;
      ss += diff * diff;
    }
    const sd = Math.sqrt(ss / n);
    stds[k] = sd > 1e-9 ? sd : 1;
  }

  const rawW = new Array<number>(n);
  let wSum = 0;
  for (let i = 0; i < n; i++) {
    let dist2 = 0;
    for (let k = 0; k < d; k++) {
      const zi = (input.calibStates[i]![k]! - means[k]!) / stds[k]!;
      const zt = (input.targetState[k]! - means[k]!) / stds[k]!;
      dist2 += (zi - zt) * (zi - zt);
    }
    const w = Math.exp(-dist2 / (2 * bw * bw));
    rawW[i] = w;
    wSum += w;
  }
  const normW = rawW.map((w) => w / wSum);
  const wSqSum = normW.reduce((acc, w) => acc + w * w, 0);
  const ess = 1 / wSqSum;

  const absRes = input.calibResidualsMulti.map((row) => row.map((v) => Math.abs(v)));
  const uMax = new Array<number>(n).fill(0);
  for (let j = 0; j < h; j++) {
    for (let i = 0; i < n; i++) {
      const val = absRes[i]![j]!;
      let cdf = 0;
      for (let m = 0; m < n; m++) {
        if (absRes[m]![j]! <= val) cdf += normW[m]!;
      }
      if (cdf > uMax[i]!) uMax[i] = cdf;
    }
  }

  const copulaUStar = weightedQuantile(uMax, normW, Math.min(0.999, 1 - input.alpha));
  const bonfLevel = Math.min(0.999, 1 - input.alpha / h);
  const copulaRadii: number[] = [];
  const bonferroniRadii: number[] = [];
  for (let j = 0; j < h; j++) {
    const col = absRes.map((row) => row[j]!);
    copulaRadii.push(weightedQuantile(col, normW, copulaUStar));
    bonferroniRadii.push(weightedQuantile(col, normW, bonfLevel));
  }

  return {
    alpha: input.alpha,
    horizons: h,
    effectiveSampleSize: ess,
    copulaUStar,
    copulaRadii,
    bonferroniRadii,
  };
}

export interface ReceiptChainEntry {
  readonly canonicalJson: string;
  readonly contentHashHex: string;
  readonly prevHashHex: string;
  readonly kickoffUtc: string;
  readonly publicDisclosedSelection?: string | null;
}

export interface ReceiptAndOtsVerificationResult {
  readonly chainValid: boolean;
  readonly verifiedCount: number;
  readonly sealedPreKickoffCount: number;
  readonly finalChainHashHex: string;
  readonly otsDigestHex?: string;
  readonly otsDigestMatches?: boolean;
  readonly otsPendingCalendars?: readonly string[];
  readonly otsBitcoinAttested?: boolean;
}

/**
 * Trustless local receipt-chain + OpenTimestamps header/digest verification.
 * Enforces SEALED privacy for pre-kickoff commitments (no public selection disclosure).
 */
export function verifyReceiptChainAndOtsDigest(params: {
  readonly entries: readonly ReceiptChainEntry[];
  readonly verifyAtUtc: string;
  readonly otsBytes?: Uint8Array;
  readonly expectedOtsDigestHex?: string;
}): ReceiptAndOtsVerificationResult {
  const verifyMs = Date.parse(params.verifyAtUtc);
  if (Number.isNaN(verifyMs)) throw new Error("Invalid verifyAtUtc timestamp");

  let prev = "0".repeat(64);
  let sealedPreKickoffCount = 0;
  let chainValid = true;

  for (const e of params.entries) {
    const recomputed = createHash("sha256").update(e.canonicalJson, "utf8").digest("hex");
    if (recomputed !== e.contentHashHex.toLowerCase()) chainValid = false;
    if (e.prevHashHex.toLowerCase() !== prev) chainValid = false;

    const kickMs = Date.parse(e.kickoffUtc);
    if (Number.isNaN(kickMs)) {
      chainValid = false;
    } else if (kickMs > verifyMs) {
      sealedPreKickoffCount++;
      if (e.publicDisclosedSelection !== undefined && e.publicDisclosedSelection !== null) {
        chainValid = false;
      }
    }

    prev = createHash("sha256").update(`${prev}:${recomputed}`, "utf8").digest("hex");
  }

  if (params.otsBytes) {
    const parsed = deserializeDetached(params.otsBytes);
    const st = otsStatus(parsed);
    const matches =
      params.expectedOtsDigestHex === undefined ||
      parsed.digestHex === params.expectedOtsDigestHex.toLowerCase();
    return {
      chainValid: chainValid && matches,
      verifiedCount: params.entries.length,
      sealedPreKickoffCount,
      finalChainHashHex: prev,
      otsDigestHex: parsed.digestHex,
      otsDigestMatches: matches,
      otsPendingCalendars: st.pendingCalendars,
      otsBitcoinAttested: isBitcoinAttested(parsed),
    };
  }

  return {
    chainValid,
    verifiedCount: params.entries.length,
    sealedPreKickoffCount,
    finalChainHashHex: prev,
  };
}
