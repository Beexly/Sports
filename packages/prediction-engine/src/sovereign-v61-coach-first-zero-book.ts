/**
 * Sovereign V61 - True Coach-First Zero-Bookmaker Firewall, 2-Band Concept-Conditioned
 * Receiver Share Router, NFL Rule 4-3-2 Clock Gate & Empirical-World Anchor-Parlay
 * Engine (`BK-547..BK-556`).
 *
 * Pure 7-bit ASCII. Clean-room first-principles TypeScript mirror (< 1e-9 parity with Python).
 */

import { createHash } from "node:crypto";

export const SOVEREIGN_V61_FORBIDDEN_PRE_STAGE5_BOOK_KEYS = [
  "posted_home_spread",
  "posted_total",
  "open_home_spread",
  "open_total",
  "spread_line",
  "total_line",
  "market_line",
  "core_lines",
  "board_line",
  "dk_line",
  "prizepicks",
  "underdog",
  "american_odds",
  "over_american",
  "under_american",
  "devig",
  "vegas",
  "clv",
] as const;

export class BookmakerContaminationError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "BookmakerContaminationError";
  }
}

function canonicalJson(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => canonicalJson(item)).join(",")}]`;
  }
  const obj = value as Record<string, unknown>;
  const keys = Object.keys(obj).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(obj[k])}`).join(",")}}`;
}

/**
 * BK-547: Recursively verifies that zero sportsbook spreads, totals, odds, or prop lines
 * appear anywhere in the Coach-First payload prior to Stage 5.
 */
export function assertZeroBookmakerContaminationPreStage5(
  payload: unknown,
  path = "root",
): string {
  if (Array.isArray(payload)) {
    for (let i = 0; i < payload.length; i += 1) {
      assertZeroBookmakerContaminationPreStage5(payload[i], `${path}[${i}]`);
    }
  } else if (payload !== null && typeof payload === "object") {
    const rec = payload as Record<string, unknown>;
    for (const [k, v] of Object.entries(rec)) {
      const kLow = k.toLowerCase();
      for (const banned of SOVEREIGN_V61_FORBIDDEN_PRE_STAGE5_BOOK_KEYS) {
        if (kLow.includes(banned)) {
          throw new BookmakerContaminationError(
            `COACH_FIRST_FIREWALL_VIOLATION at ${path}.${k}: forbidden bookmaker key '${banned}'`,
          );
        }
      }
      assertZeroBookmakerContaminationPreStage5(v, `${path}.${k}`);
    }
  }
  return createHash("sha256").update(canonicalJson(payload), "utf8").digest("hex");
}

/**
 * NFL Rule 4-3-2 Out-of-Bounds Clock Gate:
 * OOB stops the game clock until snap ONLY inside Q2 <= 120s (halfIdx=0) or Q4 <= 300s (halfIdx=1).
 */
export function isNflRule432OobClockStopWindow(halfIdx: 0 | 1, halfClockSec: number): boolean {
  return (halfIdx === 0 && halfClockSec <= 120.0) || (halfIdx === 1 && halfClockSec <= 300.0);
}

export interface TwoBandReceiverCandidate {
  name: string;
  position: "WR" | "TE" | "RB";
  baseRecPerGame: number;
  adot: number;
  isTopActiveWr: boolean;
  isInlineTe1Blocking: boolean;
  isQuestionable: boolean;
}

export interface TwoBandShareResult {
  bandAShortScreenShares: Record<string, number>;
  bandBInterDeepShares: Record<string, number>;
}

function sigmoidBounded(x: number): number {
  const z = Math.max(-12.0, Math.min(12.0, x));
  return 1.0 / (1.0 + Math.exp(-z));
}

/**
 * BK-553: Deterministic 2-Band Concept-Conditioned Receiver Share Router
 * (`Band A: Short/Screen` vs `Band B: Intermediate/Deep`, matching Python < 1e-9).
 */
export function computeTwoBandConceptReceiverShares(
  candidates: readonly TwoBandReceiverCandidate[],
  wrTeStartersOutCount: number,
): TwoBandShareResult {
  const rawA: number[] = [];
  const rawB: number[] = [];
  const vacCount = Math.min(2, Math.max(0, wrTeStartersOutCount));

  for (const p of candidates) {
    const baseRec = Math.max(0.15, p.baseRecPerGame);
    const downfieldPref = sigmoidBounded((p.adot - 7.2) / 2.8);
    const shortPref = 1.0 - downfieldPref;
    const wrVacBoost = p.isTopActiveWr && wrTeStartersOutCount >= 2 ? 1.0 + 0.22 * vacCount : 1.0;
    const teBlockTax = p.isInlineTe1Blocking ? 0.54 : 1.0;
    const qTax = p.isQuestionable ? 0.88 : 1.0;

    const wa =
      baseRec *
      (0.30 + 0.70 * shortPref) *
      (p.isTopActiveWr && wrTeStartersOutCount >= 2 ? 1.10 : 1.0) *
      teBlockTax *
      qTax;
    let wb = baseRec * (0.15 + 0.85 * downfieldPref) * wrVacBoost * teBlockTax * qTax;
    if (p.position === "RB") {
      wb *= 0.22;
    }
    rawA.push(Math.max(0.02, wa));
    rawB.push(Math.max(0.01, wb));
  }

  const sumARaw = rawA.reduce((acc, v) => acc + v, 0);
  const sumBRaw = rawB.reduce((acc, v) => acc + v, 0);
  const depthA = 0.08 * sumARaw;
  const depthB = 0.07 * sumBRaw;
  const denomA = sumARaw + depthA;
  const denomB = sumBRaw + depthB;

  const bandAShortScreenShares: Record<string, number> = {};
  const bandBInterDeepShares: Record<string, number> = {};
  for (let i = 0; i < candidates.length; i += 1) {
    const cand = candidates[i];
    if (!cand) continue;
    const ra = rawA[i] ?? 0;
    const rb = rawB[i] ?? 0;
    bandAShortScreenShares[cand.name] = denomA > 0 ? ra / denomA : 0;
    bandBInterDeepShares[cand.name] = denomB > 0 ? rb / denomB : 0;
  }
  bandAShortScreenShares.OTHER_DEPTH_REC = denomA > 0 ? depthA / denomA : 0;
  bandBInterDeepShares.OTHER_DEPTH_REC = denomB > 0 ? depthB / denomB : 0;
  return { bandAShortScreenShares, bandBInterDeepShares };
}

export function americanToDecimalOddsV61(odds: number): number {
  if (odds > 0) {
    return 1.0 + odds / 100.0;
  }
  return 1.0 + 100.0 / Math.abs(odds);
}

export function decimalToAmericanOddsV61(dec: number): number {
  if (dec <= 1.0001) {
    return -10000;
  }
  if (dec >= 2.0) {
    return Math.round((dec - 1.0) * 100.0);
  }
  return -Math.round(100.0 / (dec - 1.0));
}

export function wilsonLower90V61(pHat: number, n: number): number {
  const z = 1.644854;
  const z2 = z * z;
  const nf = Math.max(1.0, n);
  const denom = 1.0 + z2 / nf;
  const center = pHat + z2 / (2.0 * nf);
  const rad = z * Math.sqrt((pHat * (1.0 - pHat) + z2 / (4.0 * nf)) / nf);
  return Math.max(0.0, (center - rad) / denom);
}

export interface EmpiricalAnchorEdgeParlayInput {
  anchorLabel: string;
  anchorAmericanOdds: number;
  anchorHits: readonly boolean[];
  edgeLabel: string;
  edgeAmericanOdds: number;
  edgeHits: readonly boolean[];
}

export interface EmpiricalAnchorEdgeParlayResult {
  anchorLeg: string;
  anchorOdds: number;
  anchorSimProb: number;
  edgeLeg: string;
  edgeOdds: number;
  edgeSimProb: number;
  combinedDecimalOdds: number;
  combinedAmericanOdds: number;
  parlayBreakevenProb: number;
  empiricalWorldJointProb: number;
  jointProbLow90: number;
  coachScriptCorrelationLift: number;
  expectedRoiPct: number;
  recommendedUnits: number;
  passesGate: boolean;
}

/**
 * BK-556: Exact Empirical-World Coach-Script Anchor (~-310) + Mispriced Edge (~-110)
 * Two-Leg Parlay Evaluator (`< 1e-9` parity with Python `evaluate_books_last_and_anchor_parlays`).
 */
export function evaluateEmpiricalAnchorEdgeParlay(
  input: EmpiricalAnchorEdgeParlayInput,
): EmpiricalAnchorEdgeParlayResult {
  const n = Math.min(input.anchorHits.length, input.edgeHits.length);
  if (n <= 0) {
    throw new Error("evaluateEmpiricalAnchorEdgeParlay requires at least 1 simulated world");
  }
  let cAnc = 0;
  let cEd = 0;
  let cJoint = 0;
  for (let i = 0; i < n; i += 1) {
    const a = Boolean(input.anchorHits[i]);
    const e = Boolean(input.edgeHits[i]);
    if (a) cAnc += 1;
    if (e) cEd += 1;
    if (a && e) cJoint += 1;
  }
  const pAnc = cAnc / n;
  const pEd = cEd / n;
  const pJoint = cJoint / n;
  const corrLift = pJoint - pAnc * pEd;

  const decComb =
    americanToDecimalOddsV61(input.anchorAmericanOdds) *
    americanToDecimalOddsV61(input.edgeAmericanOdds);
  const amComb = decimalToAmericanOddsV61(decComb);
  const beComb = 1.0 / decComb;
  const evRoi = pJoint * decComb - 1.0;
  const pJLow90 = wilsonLower90V61(pJoint, n);
  const bNet = decComb - 1.0;
  const kellyFull = Math.max(0.0, (pJoint * decComb - 1.0) / Math.max(0.1, bNet));
  const recUnits = Math.round(Math.min(1.5, 0.25 * kellyFull * 10.0) * 100.0) / 100.0;
  const passesGate =
    input.anchorAmericanOdds >= -420 &&
    input.anchorAmericanOdds <= -195 &&
    input.edgeAmericanOdds >= -145 &&
    input.edgeAmericanOdds <= 125 &&
    corrLift >= -0.015 &&
    evRoi > 0.035 &&
    pJLow90 > beComb;

  return {
    anchorLeg: input.anchorLabel,
    anchorOdds: input.anchorAmericanOdds,
    anchorSimProb: pAnc,
    edgeLeg: input.edgeLabel,
    edgeOdds: input.edgeAmericanOdds,
    edgeSimProb: pEd,
    combinedDecimalOdds: decComb,
    combinedAmericanOdds: amComb,
    parlayBreakevenProb: beComb,
    empiricalWorldJointProb: pJoint,
    jointProbLow90: pJLow90,
    coachScriptCorrelationLift: corrLift,
    expectedRoiPct: evRoi * 100.0,
    recommendedUnits: recUnits,
    passesGate,
  };
}
