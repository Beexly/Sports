/**
 * Sovereign V59 (Phases 141-143, BK-518..BK-534): Out-of-the-Box NFL Mechanisms,
 * Exact Pick'em `(Win, Push, DNP-Reboot)` Multinomial DP, Scale-Aware NegBin/t6
 * Line-Gap & Integer Push Pricing, Anti-Cannibalization Correlation Firewall,
 * and NBA / NHL / CFB Multi-Sport Structural Situational Operators.
 *
 * Terms & Clean-Room Notices: Scholarly metadata retrieved in compliance with the
 * OpenAlex Terms of Use (https://help.openalex.org/) and arXiv API Terms of Use
 * (https://info.arxiv.org/help/api/index.html; thank you to arXiv for open-access
 * interoperability). Kaggle Big Data Bowl competition datasets (CC BY-NC 4.0) and
 * copyleft/unlicensed repositories are strictly quarantined to clean-room
 * mathematical study (commercial_runtime_allowed: false).
 *
 * Pure deterministic TypeScript mirror (< 1e-9 parity with Python V59 kernels).
 * Zero I/O, zero MODEL_VERSION mutation.
 */

export const SOVEREIGN_V59_CLEAN_ROOM_POLICY = {
  version: "GSE_SOVEREIGN_MASTER_ENGINE_V59",
  commercialRuntimeAllowedForCcByNcAndCopyleft: false,
  termsNotice:
    "Terms & Clean-Room Notices: Scholarly metadata retrieved in compliance with the OpenAlex Terms of Use (https://help.openalex.org/) and arXiv API Terms of Use (https://info.arxiv.org/help/api/index.html; thank you to arXiv for open-access interoperability). Kaggle Big Data Bowl competition datasets (CC BY-NC 4.0) and copyleft/unlicensed repositories are strictly quarantined to clean-room mathematical study (commercial_runtime_allowed: false).",
} as const;

function roundN(x: number, decimals: number): number {
  const f = 10 ** decimals;
  return Math.round((x + Number.EPSILON) * f) / f;
}

/** 9-term Lanczos log-gamma accurate to < 1e-14 for z > 0. */
function logGamma(z: number): number {
  const p = [
    0.99999999999980993,
    676.5203681218851,
    -1259.1392167224028,
    771.32342877765313,
    -176.61502916214059,
    12.507343278686905,
    -0.13857109526572012,
    9.9843695780195716e-6,
    1.5056327351493116e-7,
  ] as const;
  if (z < 0.5) {
    return Math.log(Math.PI / Math.sin(Math.PI * z)) - logGamma(1.0 - z);
  }
  const zm1 = z - 1.0;
  let x = p[0];
  for (let i = 1; i < p.length; i++) {
    x += p[i]! / (zm1 + i);
  }
  const t = zm1 + 7.5;
  return 0.5 * Math.log(2.0 * Math.PI) + (zm1 + 0.5) * Math.log(t) - t + Math.log(x);
}

// ============================================================================
// 1. BK-518: NFL Spot-Foul DPI Yardage Cannibalization Paradox
// ============================================================================

export interface DpiSpotFoulResult {
  readonly expectedTeamDpiDrawn: number;
  readonly phantomSpotFoulYards: number;
  readonly teamPointsBoost: number;
  readonly rbGoallineTdProbBoost: number;
  readonly wrRobbedRecYards: number;
  readonly qbRobbedPassYards: number;
}

export function computeDpiSpotFoulCannibalization(
  crewDpiPerGame: number,
  qbAdotYds: number,
  oppManCoverageRate: number,
  wrAirYardsShare: number,
  leagueDpiPerGame = 1.12,
): DpiSpotFoulResult {
  const crewRatio = Math.max(0.35, Math.min(2.4, crewDpiPerGame / Math.max(0.25, leagueDpiPerGame)));
  const depthMult = 1.0 + 0.085 * Math.max(-3.0, Math.min(6.0, qbAdotYds - 8.0));
  const manMult = 1.0 + 0.9 * Math.max(-0.2, Math.min(0.35, oppManCoverageRate - 0.28));
  const expectedTeamDpiDrawn = 0.5 * leagueDpiPerGame * crewRatio * depthMult * manMult;
  const phantomSpotFoulYards = expectedTeamDpiDrawn * 15.91;
  const teamPointsBoost = expectedTeamDpiDrawn * 1.4156 * 0.48;
  const rbGoallineTdProbBoost = Math.min(0.08, expectedTeamDpiDrawn * 0.024);
  const wrRobbedRecYards = -phantomSpotFoulYards * Math.max(0.0, Math.min(0.65, wrAirYardsShare)) * 0.38;
  const qbRobbedPassYards = -phantomSpotFoulYards * 0.38;
  return {
    expectedTeamDpiDrawn: roundN(expectedTeamDpiDrawn, 6),
    phantomSpotFoulYards: roundN(phantomSpotFoulYards, 6),
    teamPointsBoost: roundN(teamPointsBoost, 6),
    rbGoallineTdProbBoost: roundN(rbGoallineTdProbBoost, 6),
    wrRobbedRecYards: roundN(wrRobbedRecYards, 6),
    qbRobbedPassYards: roundN(qbRobbedPassYards, 6),
  };
}

// ============================================================================
// 2. BK-519: Mid-Season Trade Playbook Acclimation Curve
// ============================================================================

const TRADE_ACCLIMATION_PARAMS: Readonly<Record<string, readonly [number, number]>> = {
  QB: [0.58, 0.42],
  WR: [0.46, 0.55],
  TE: [0.44, 0.52],
  RB: [0.36, 0.68],
  OL: [0.32, 0.6],
  CB: [0.28, 0.65],
  S: [0.26, 0.68],
  LB: [0.24, 0.72],
  DL: [0.18, 0.85],
  EDGE: [0.16, 0.88],
};

export interface MidseasonTradeAcclimationResult {
  readonly acclimationMultiplier: number;
  readonly projectedSnapShare: number;
  readonly teammateAbsorptionSnapDelta: number;
}

export function computeMidseasonTradeAcclimation(
  position: string,
  weeksWithNewTeam: number,
  preTradeSnapShare: number,
  familiarCoordinator = false,
): MidseasonTradeAcclimationResult {
  const pos = (position || "WR").toUpperCase().trim();
  const [betaBase, lam] = TRADE_ACCLIMATION_PARAMS[pos] ?? [0.4, 0.6];
  const beta0 = familiarCoordinator ? betaBase * 0.65 : betaBase;
  const dw = Math.max(1, Math.trunc(weeksWithNewTeam));
  const rawMult = 1.0 - beta0 * Math.exp(-lam * (dw - 1));
  const acclimationMultiplier = Math.max(0.25, Math.min(1.0, rawMult));
  const projectedSnapShare = Math.max(0.0, Math.min(1.0, preTradeSnapShare * acclimationMultiplier));
  const teammateAbsorptionSnapDelta = Math.max(0.0, preTradeSnapShare - projectedSnapShare);
  return {
    acclimationMultiplier: roundN(acclimationMultiplier, 6),
    projectedSnapShare: roundN(projectedSnapShare, 6),
    teammateAbsorptionSnapDelta: roundN(teammateAbsorptionSnapDelta, 6),
  };
}

// ============================================================================
// 3. BK-520: Deconfounded Asymmetric Contact-Load Debt & Post-OT Fatigue
// ============================================================================

export interface ContactLoadFatigueResult {
  readonly ownContactLoadDebtPts: number;
  readonly oppContactLoadDebtPts: number;
  readonly threeIn11DaysActive: number;
  readonly netMarginAdjustmentPts: number;
  readonly q4DefensiveEpaFatigueTax: number;
}

export function computeCumulativeContactLoadAndOtFatigue(
  daysSincePrevGame: number,
  daysSpanLast3Games: number,
  prevGameWentOt: boolean,
  consecutiveRoadGames: number,
  oppDaysSincePrevGame = 7.0,
  oppPrevGameWentOt = false,
  oppDaysSpanLast3Games = 14.0,
): ContactLoadFatigueResult {
  const threeIn11Flag = daysSpanLast3Games <= 11.5 ? 1.0 : 0.0;
  const oppThreeIn11 = oppDaysSpanLast3Games <= 11.5 ? 1.0 : 0.0;
  const shortRestDebt = Math.max(0.0, (7.0 - daysSincePrevGame) * 0.32);
  const compressionDebt = 0.65 * threeIn11Flag + Math.max(0.0, (14.0 - daysSpanLast3Games) * 0.12);
  const otDebt = prevGameWentOt ? 0.72 : 0.0;
  const roadStreakDebt = 0.26 * Math.max(0, Math.trunc(consecutiveRoadGames) - 1);
  const ownFatiguePts = shortRestDebt + compressionDebt + otDebt + roadStreakDebt;

  const oppShort = Math.max(0.0, (7.0 - oppDaysSincePrevGame) * 0.32);
  const oppComp = 0.65 * oppThreeIn11 + Math.max(0.0, (14.0 - oppDaysSpanLast3Games) * 0.12);
  const oppOt = oppPrevGameWentOt ? 0.72 : 0.0;
  const oppFatiguePts = oppShort + oppComp + oppOt;
  const netMarginAdjPts = oppFatiguePts - ownFatiguePts;
  const q4DefEpaTax = 0.015 * (ownFatiguePts + 0.5 * oppFatiguePts);
  return {
    ownContactLoadDebtPts: roundN(ownFatiguePts, 6),
    oppContactLoadDebtPts: roundN(oppFatiguePts, 6),
    threeIn11DaysActive: threeIn11Flag,
    netMarginAdjustmentPts: roundN(netMarginAdjPts, 6),
    q4DefensiveEpaFatigueTax: roundN(q4DefEpaTax, 6),
  };
}

// ============================================================================
// 4. BK-521: 2026 Dynamic Kickoff (35-yd Touchback) Wind x Field Position
// ============================================================================

export interface DynamicKickoffWindResult {
  readonly projectedTouchback35Rate: number;
  readonly projectedLandingZonePenalty40Rate: number;
  readonly expectedStartOwnYardline: number;
  readonly shortFieldEpSubsidyPerDrive: number;
}

export function computeDynamicKickoffWindFieldPosition(
  windMph: number,
  isDome: boolean,
  tempF = 58.0,
): DynamicKickoffWindResult {
  let tbRate: number;
  let oobOrShortRate: number;
  let expectedOwnYardline: number;
  if (isDome) {
    tbRate = 0.195;
    oobOrShortRate = 0.018;
    expectedOwnYardline = 30.15;
  } else {
    const w = Math.max(0.0, windMph);
    const coldDrag = Math.max(0.0, (50.0 - tempF) * 0.035);
    tbRate = Math.min(0.42, Math.max(0.08, 0.145 + 0.0045 * Math.max(0.0, w - 10.0) - 0.0018 * coldDrag));
    oobOrShortRate = Math.min(0.095, 0.02 + 0.0028 * Math.max(0.0, w - 12.0));
    expectedOwnYardline =
      30.25 + 0.14 * Math.max(0.0, w - 10.0) + 9.75 * (oobOrShortRate - 0.02) + 0.03 * coldDrag;
  }
  const fieldPosEpSubsidy = (expectedOwnYardline - 30.15) * 0.062;
  return {
    projectedTouchback35Rate: roundN(tbRate, 6),
    projectedLandingZonePenalty40Rate: roundN(oobOrShortRate, 6),
    expectedStartOwnYardline: roundN(expectedOwnYardline, 6),
    shortFieldEpSubsidyPerDrive: roundN(fieldPosEpSubsidy, 6),
  };
}

// ============================================================================
// 5. BK-522: Late-Season Elimination Rookie Pivot & Clinch Rest
// ============================================================================

export interface LateSeasonMotivationResult {
  readonly eliminatedEvaluationRegime: number;
  readonly snapShareMultiplier: number;
  readonly usageShareBonus: number;
}

export function computeLateSeasonEliminationAndClinchAdjustment(
  week: number,
  teamWins: number,
  teamLosses: number,
  clinchedLockedSeed: boolean,
  isRookieDay1Day2: boolean,
  isQuestionableVeteran: boolean,
  yardsToContractIncentive = 999.0,
): LateSeasonMotivationResult {
  const wk = Math.trunc(week);
  const gp = Math.max(1, Math.trunc(teamWins) + Math.trunc(teamLosses));
  const winPct = teamWins / gp;
  const eliminatedRegime = wk >= 12 && gp >= 10 && winPct <= 0.275;
  let snapMult = 1.0;
  let targetRushBonusShare = 0.0;

  if (clinchedLockedSeed && wk >= 17) {
    snapMult = isRookieDay1Day2 ? 1.38 : 0.35;
  } else if (eliminatedRegime) {
    const lateProg = Math.min(1.0, (wk - 11) / 6.0);
    if (isRookieDay1Day2) {
      snapMult = 1.0 + 0.22 * lateProg;
      targetRushBonusShare += 0.028 * lateProg;
    } else if (isQuestionableVeteran) {
      snapMult = 1.0 - 0.34 * lateProg;
    }
  }

  if (wk >= 16 && yardsToContractIncentive > 0.0 && yardsToContractIncentive <= 115.0 && !clinchedLockedSeed) {
    const urgency = 1.0 - yardsToContractIncentive / 140.0;
    targetRushBonusShare += 0.045 * Math.max(0.2, urgency);
  }

  return {
    eliminatedEvaluationRegime: eliminatedRegime ? 1.0 : 0.0,
    snapShareMultiplier: roundN(snapMult, 6),
    usageShareBonus: roundN(targetRushBonusShare, 6),
  };
}

// ============================================================================
// 6. BK-523: Shin (1993) Insider-Trading Devigger & Exact Pick'em Multinomial DP
// ============================================================================

export function devigShinTwoWay(overAmerican: number, underAmerican: number): readonly [number, number] {
  const imp = (odds: number): number =>
    odds < 0 ? Math.abs(odds) / (Math.abs(odds) + 100.0) : 100.0 / (odds + 100.0);

  const q1 = imp(overAmerican);
  const q2 = imp(underAmerican);
  const s = q1 + q2;
  if (s <= 1.000001) {
    const d = Math.max(s, 1e-9);
    return [roundN(q1 / d, 6), roundN(q2 / d, 6)] as const;
  }

  let lo = 0.0;
  let hi = Math.min(0.45, s - 1.0 + 0.05);
  for (let i = 0; i < 45; i++) {
    const mid = 0.5 * (lo + hi);
    const denom = 2.0 * (1.0 - mid);
    const p1 = (Math.sqrt(mid * mid + (4.0 * (1.0 - mid) * (q1 * q1)) / s) - mid) / denom;
    const p2 = (Math.sqrt(mid * mid + (4.0 * (1.0 - mid) * (q2 * q2)) / s) - mid) / denom;
    if (p1 + p2 > 1.0) {
      lo = mid;
    } else {
      hi = mid;
    }
  }
  const z = 0.5 * (lo + hi);
  const denom = 2.0 * (1.0 - z);
  const p1 = (Math.sqrt(z * z + (4.0 * (1.0 - z) * (q1 * q1)) / s) - z) / denom;
  const p2 = 1.0 - p1;
  return [roundN(p1, 6), roundN(p2, 6)] as const;
}

export type PickemSlipType = "6_flex" | "5_flex" | "3_power" | "2_power";

const FLEX_PAYOUT_TABLES: Readonly<Record<PickemSlipType, Readonly<Record<number, Readonly<Record<number, number>>>>>> = {
  "6_flex": {
    6: { 6: 25.0, 5: 2.0, 4: 0.4 },
    5: { 5: 10.0, 4: 2.0, 3: 0.4 },
    4: { 4: 5.0, 3: 1.5 },
    3: { 3: 2.25, 2: 1.25 },
    2: { 2: 3.0 },
    1: { 1: 1.0, 0: 1.0 },
    0: { 0: 1.0 },
  },
  "5_flex": {
    5: { 5: 10.0, 4: 2.0, 3: 0.4 },
    4: { 4: 5.0, 3: 1.5 },
    3: { 3: 2.25, 2: 1.25 },
    2: { 2: 3.0 },
    1: { 1: 1.0, 0: 1.0 },
    0: { 0: 1.0 },
  },
  "3_power": {
    3: { 3: 6.0 },
    2: { 2: 3.0 },
    1: { 1: 1.0, 0: 1.0 },
    0: { 0: 1.0 },
  },
  "2_power": {
    2: { 2: 3.0 },
    1: { 1: 1.0, 0: 1.0 },
    0: { 0: 1.0 },
  },
};

export interface PickemMultinomialSlipResult {
  readonly expectedPayoutMultiplier: number;
  readonly slipRoiPct: number;
  readonly profitProbability: number;
  readonly pushOrRebootDowngradeProb: number;
}

export function computeExactPickemMultinomialSlipEv(
  legs: ReadonlyArray<readonly [pWin: number, pPush: number, pDnpReboot: number]>,
  slipType: PickemSlipType = "6_flex",
): PickemMultinomialSlipResult {
  const table = FLEX_PAYOUT_TABLES[slipType] ?? FLEX_PAYOUT_TABLES["6_flex"];
  let dp = new Map<string, number>([["0:0", 1.0]]);
  for (const [pwRaw, pPushRaw, pRebRaw] of legs) {
    const pVoid = Math.max(0.0, Math.min(0.95, pPushRaw + pRebRaw));
    const pW = Math.max(0.0, Math.min(1.0 - pVoid, pwRaw));
    const pL = Math.max(0.0, 1.0 - pW - pVoid);
    const nxt = new Map<string, number>();
    for (const [stateKey, mass] of dp.entries()) {
      const [actStr, wStr] = stateKey.split(":");
      const act = Number(actStr);
      const w = Number(wStr);
      if (pW > 0.0) {
        const k1 = `${act + 1}:${w + 1}`;
        nxt.set(k1, (nxt.get(k1) ?? 0.0) + mass * pW);
      }
      if (pL > 0.0) {
        const k2 = `${act + 1}:${w}`;
        nxt.set(k2, (nxt.get(k2) ?? 0.0) + mass * pL);
      }
      if (pVoid > 0.0) {
        const k3 = `${act}:${w}`;
        nxt.set(k3, (nxt.get(k3) ?? 0.0) + mass * pVoid);
      }
    }
    dp = nxt;
  }

  let expectedReturn = 0.0;
  let pProfit = 0.0;
  let pDowngraded = 0.0;
  const nLegs = legs.length;
  for (const [stateKey, mass] of dp.entries()) {
    const [actStr, wStr] = stateKey.split(":");
    const act = Number(actStr);
    const w = Number(wStr);
    const mult = table[act]?.[w] ?? 0.0;
    expectedReturn += mass * mult;
    if (mult > 1.0) pProfit += mass;
    if (act < nLegs) pDowngraded += mass;
  }
  const roiPct = (expectedReturn - 1.0) * 100.0;
  return {
    expectedPayoutMultiplier: roundN(expectedReturn, 6),
    slipRoiPct: roundN(roiPct, 4),
    profitProbability: roundN(pProfit, 6),
    pushOrRebootDowngradeProb: roundN(pDowngraded, 6),
  };
}

// ============================================================================
// 7. BK-524: Scale-Aware Discrete NegBin / Continuous t6 Line-Gap & Push Mass
// ============================================================================

const DISCRETE_DISPERSION_R: Readonly<Record<string, number>> = {
  receptions: 5.5,
  pass_tds: 8.0,
  ints: 10.0,
  rush_att: 7.5,
  pass_att: 14.0,
  pass_comp: 12.0,
  threes: 4.2,
  sog: 5.8,
  saves: 16.0,
  reb: 8.5,
  ast: 6.5,
};

const CONTINUOUS_SIGMA: Readonly<Record<string, number>> = {
  pass_yds: 64.0,
  rec_yds: 28.0,
  rush_yds: 24.0,
  rush_rec_yds: 31.0,
  pts: 6.8,
  pra: 9.2,
};

function negbinPmf(k: number, mu: number, r: number): number {
  if (k < 0 || mu <= 0.0) {
    return k === 0 && mu <= 0.0 ? 1.0 : 0.0;
  }
  const p = r / (r + mu);
  const logC = logGamma(k + r) - logGamma(k + 1.0) - logGamma(r);
  return Math.exp(logC + r * Math.log(p) + k * Math.log(1.0 - p));
}

export interface ScaleAwarePropProbResult {
  readonly pWinUnconditional: number;
  readonly pPushInteger: number;
  readonly pLossUnconditional: number;
  readonly pWinGivenAction: number;
}

export function computeScaleAwarePropProbAndPush(
  statKey: string,
  softLine: number,
  sharpMeanOrLine: number,
  direction = "OVER",
  sharpFairProbAtSharpLine = 0.5,
): ScaleAwarePropProbResult {
  const sk = (statKey || "").toLowerCase().trim();
  const side = (direction || "OVER").toUpperCase().trim();
  const isIntegerLine = Math.abs(softLine - Math.round(softLine)) < 1e-6;

  let pOver: number;
  let pUnder: number;
  let pPush: number;

  const rDisp = DISCRETE_DISPERSION_R[sk];
  if (rDisp !== undefined) {
    const pTarget = Math.min(0.92, Math.max(0.08, sharpFairProbAtSharpLine));
    const sLine = sharpMeanOrLine;
    const sIsInt = Math.abs(sLine - Math.round(sLine)) < 1e-6;

    const condOverAtSharp = (muCand: number): number => {
      if (sIsInt) {
        const ks = Math.round(sLine);
        let pLt = 0.0;
        for (let k = 0; k < Math.max(0, ks); k++) pLt += negbinPmf(k, muCand, rDisp);
        const pEq = ks >= 0 ? negbinPmf(ks, muCand, rDisp) : 0.0;
        const pGt = Math.max(0.0, 1.0 - pLt - pEq);
        return pGt / Math.max(1e-9, pGt + pLt);
      }
      const kf = Math.floor(sLine);
      let pLe = 0.0;
      for (let k = 0; k <= Math.max(-1, kf); k++) pLe += negbinPmf(k, muCand, rDisp);
      return Math.max(0.0, 1.0 - pLe);
    };

    let loM = 0.05;
    let hiM = Math.max(15.0, sLine * 3.0 + 10.0);
    for (let iter = 0; iter < 40; iter++) {
      const midM = 0.5 * (loM + hiM);
      if (condOverAtSharp(midM) < pTarget) {
        loM = midM;
      } else {
        hiM = midM;
      }
    }
    const mu = 0.5 * (loM + hiM);

    const kLine = Math.round(softLine);
    if (isIntegerLine) {
      let pLess = 0.0;
      for (let k = 0; k < Math.max(0, kLine); k++) pLess += negbinPmf(k, mu, rDisp);
      pPush = kLine >= 0 ? negbinPmf(kLine, mu, rDisp) : 0.0;
      pOver = Math.max(0.0, 1.0 - pLess - pPush);
      pUnder = pLess;
    } else {
      const kFloor = Math.floor(softLine);
      let sumUnder = 0.0;
      for (let k = 0; k <= Math.max(-1, kFloor); k++) sumUnder += negbinPmf(k, mu, rDisp);
      pUnder = sumUnder;
      pPush = 0.0;
      pOver = Math.max(0.0, 1.0 - pUnder);
    }
  } else {
    const sigma = CONTINUOUS_SIGMA[sk] ?? Math.max(3.5, 0.28 * Math.max(1.0, sharpMeanOrLine));
    const p0 = Math.min(0.92, Math.max(0.08, sharpFairProbAtSharpLine));
    const sScale = sigma / 1.702;
    const muImplied = sharpMeanOrLine + sScale * Math.log(p0 / (1.0 - p0));
    if (isIntegerLine) {
      const cdfHi = 1.0 / (1.0 + Math.exp(-(softLine + 0.5 - muImplied) / sScale));
      const cdfLo = 1.0 / (1.0 + Math.exp(-(softLine - 0.5 - muImplied) / sScale));
      pPush = Math.max(0.0, cdfHi - cdfLo);
      pOver = Math.max(0.0, 1.0 - cdfHi);
      pUnder = Math.max(0.0, cdfLo);
    } else {
      const cdfL = 1.0 / (1.0 + Math.exp(-(softLine - muImplied) / sScale));
      pPush = 0.0;
      pOver = Math.max(0.0, 1.0 - cdfL);
      pUnder = Math.max(0.0, cdfL);
    }
  }

  const pWin = side === "OVER" ? pOver : pUnder;
  const pLoss = side === "OVER" ? pUnder : pOver;
  const condWin = pWin / Math.max(1e-9, pWin + pLoss);
  return {
    pWinUnconditional: roundN(pWin, 6),
    pPushInteger: roundN(pPush, 6),
    pLossUnconditional: roundN(pLoss, 6),
    pWinGivenAction: roundN(condWin, 6),
  };
}

// ============================================================================
// 8. BK-525: Signed Multi-Sport Correlation & Anti-Cannibalization Firewall
// ============================================================================

const SIGNED_PAIR_CORRELATIONS: Readonly<Record<string, number>> = {
  "NFL:pass_yds:rec_yds:true": 0.48,
  "NFL:pass_tds:rec_yds:true": 0.35,
  "NFL:pass_yds:pass_yds:false": 0.28,
  "NFL:pass_yds:rec_yds:false": 0.24,
  "NFL:pass_att:rush_yds:true": -0.34,
  "NFL:rec_yds:rec_yds:true": -0.18,
  "NBA:pts:ast:true": 0.24,
  "NBA:pts:pts:true": -0.22,
  "NBA:reb:reb:true": -0.29,
  "NHL:saves:pts:true": -0.26,
  "NHL:saves:sog:false": 0.44,
  "CFB:pass_yds:rec_yds:true": 0.51,
  "CFB:pass_att:rush_yds:true": -0.31,
};

export interface PairCorrelationFirewallResult {
  readonly baseStatRho: number;
  readonly effectiveDirectionalRho: number;
  readonly isCannibalizedNegativePair: boolean;
  readonly isSynergisticPositivePair: boolean;
}

export function evaluatePairCorrelationAndCannibalization(
  sport: string,
  statA: string,
  dirA: string,
  statB: string,
  dirB: string,
  sameTeam: boolean,
): PairCorrelationFirewallResult {
  const sp = (sport || "NFL").toUpperCase().trim();
  const sa = statA.toLowerCase().trim();
  const sb = statB.toLowerCase().trim();
  const k1 = `${sp}:${sa}:${sb}:${sameTeam}`;
  const k2 = `${sp}:${sb}:${sa}:${sameTeam}`;
  const baseRho = SIGNED_PAIR_CORRELATIONS[k1] ?? SIGNED_PAIR_CORRELATIONS[k2] ?? 0.0;
  const signMult = dirA.toUpperCase() === dirB.toUpperCase() ? 1.0 : -1.0;
  const effectiveRho = baseRho * signMult;
  return {
    baseStatRho: roundN(baseRho, 4),
    effectiveDirectionalRho: roundN(effectiveRho, 4),
    isCannibalizedNegativePair: effectiveRho <= -0.15,
    isSynergisticPositivePair: effectiveRho >= 0.2,
  };
}

// ============================================================================
// 9. BK-526..BK-528: NBA Blowout/Altitude, NHL Score-Effects/EN, CFB Sack-Rush
// ============================================================================

export interface NbaSituationalPropResult {
  readonly blowoutQ4TruncationProb: number;
  readonly projectedMinutes: number;
  readonly projectedPra: number;
  readonly netPraDeltaVsNaive: number;
}

export function computeNbaSituationalPropAdjustment(
  baseMinutes: number,
  basePraPerMin: number,
  spreadAbs: number,
  isB2bRoad: boolean,
  isHighAltitudeVenue: boolean,
  vacatedTeamUsagePct = 0.0,
  isPrimaryStar = true,
): NbaSituationalPropResult {
  const blowoutProb = 1.0 / (1.0 + Math.exp(-(spreadAbs - 12.5) / 2.8));
  const minDeltaBlowout = isPrimaryStar ? -4.8 * blowoutProb : 3.2 * blowoutProb;
  const altB2bMinTax = isB2bRoad && isHighAltitudeVenue ? -1.6 : isB2bRoad ? -0.8 : 0.0;
  const projMinutes = Math.max(8.0, Math.min(42.0, baseMinutes + minDeltaBlowout + altB2bMinTax));

  const absorbedUsg = Math.max(0.0, vacatedTeamUsagePct) * (isPrimaryStar ? 0.38 : 0.22);
  const efficiencyDrag = 1.0 - 0.0045 * absorbedUsg;
  let rateMult = (1.0 + 0.028 * absorbedUsg) * Math.max(0.86, efficiencyDrag);
  if (isB2bRoad && isHighAltitudeVenue) {
    rateMult *= 0.965;
  }

  const projPra = projMinutes * basePraPerMin * rateMult;
  return {
    blowoutQ4TruncationProb: roundN(blowoutProb, 6),
    projectedMinutes: roundN(projMinutes, 4),
    projectedPra: roundN(projPra, 4),
    netPraDeltaVsNaive: roundN(projPra - baseMinutes * basePraPerMin, 4),
  };
}

export interface NhlGoalieSogEmptyNetResult {
  readonly projectedShotsAgainst: number;
  readonly effectiveSavePct: number;
  readonly projectedGoalieSaves: number;
  readonly emptyNetGoalProb: number;
}

export function computeNhlGoalieSogAndEmptyNetHazard(
  oppBaseSog: number,
  goalieSvPct: number,
  isBackupB2bGoalie: boolean,
  teamWinProb: number,
  closeGameFinal3MinProb = 0.44,
): NhlGoalieSogEmptyNetResult {
  const scoreEffectsSogMult = 1.0 + 0.22 * (teamWinProb - 0.5);
  const projShotsAgainst = Math.max(18.0, oppBaseSog * scoreEffectsSogMult);
  let effSvPct = goalieSvPct - (isBackupB2bGoalie ? 0.011 : 0.0);
  effSvPct = Math.max(0.86, Math.min(0.935, effSvPct));
  const projSaves = projShotsAgainst * effSvPct;
  const emptyNetGoalProb = Math.max(0.0, Math.min(0.45, closeGameFinal3MinProb * 0.285));
  return {
    projectedShotsAgainst: roundN(projShotsAgainst, 4),
    effectiveSavePct: roundN(effSvPct, 5),
    projectedGoalieSaves: roundN(projSaves, 4),
    emptyNetGoalProb: roundN(emptyNetGoalProb, 5),
  };
}

export interface CfbSackAdjustedQbRushResult {
  readonly nflRulesGrossRushYards: number;
  readonly expectedSacksTaken: number;
  readonly ncaaSackYardageDeduction: number;
  readonly ncaaOfficialNetRushYards: number;
}

export function computeCfbSackAdjustedQbRushingProjection(
  designedRushCarries: number,
  designedYpc: number,
  scrambleCarries: number,
  scrambleYpc: number,
  projectedDropbacks: number,
  oppPassRushSackRate: number,
  spreadForTeam = 0.0,
  meanSackLossYds = -6.8,
): CfbSackAdjustedQbRushResult {
  const h2Throttle = spreadForTeam <= -21.0 ? 0.84 : 1.0;
  const grossRushYds = (designedRushCarries * designedYpc + scrambleCarries * scrambleYpc) * h2Throttle;
  const expectedSacks = projectedDropbacks * h2Throttle * Math.max(0.01, Math.min(0.22, oppPassRushSackRate));
  const sackYardageDeduction = expectedSacks * meanSackLossYds;
  const ncaaNetRushYds = grossRushYds + sackYardageDeduction;
  return {
    nflRulesGrossRushYards: roundN(grossRushYds, 4),
    expectedSacksTaken: roundN(expectedSacks, 4),
    ncaaSackYardageDeduction: roundN(sackYardageDeduction, 4),
    ncaaOfficialNetRushYards: roundN(ncaaNetRushYds, 4),
  };
}
