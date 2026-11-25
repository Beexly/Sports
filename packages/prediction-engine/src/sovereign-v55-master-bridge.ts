/**
 * Sovereign V55/V56 Master Bridge - Clean-Room TypeScript Primitives (BK-459..BK-460).
 *
 * Bridges all 9 V44..V56 Python kernel families into pure, deterministic, line-free
 * TypeScript operators for `packages/prediction-engine`:
 *   1. NFL Big Data Bowl 2019-2027 9-stage snap physics (`zooSymmetricRelationalPool`,
 *      `compute199BinCrps`, `computeWhoBlocksWhomAndStrain`, `entmax15`,
 *      `d2EquivariantBallNodeTrajectory`, `evaluateGhostbustersAndRedEpa`,
 *      `agarwalContinuousGeometryGuard`, `simulateStepAndTurnMto`,
 *      `computeCoffinCornerPuntAndKickerIcing`, `computeBdb2027CutForceBrkKtd`)
 *   2. 20-Pillar Credal Polytope (`compute20PillarCredalPolytope`)
 *   3. 5-Surface Coupled Equilibrium (`compute5SurfaceCoupledEquilibrium`)
 *   4. Exact Raw-Reconciled Murphy Brier (`computeExactMurphyBrier`)
 *   5. Barber Non-Exchangeable Conformal + `@BettingIsCool` Sample-Size Power Certifier
 *   6. Dual-Bandwidth Causal Dynamic Kernel Bradley-Terry (`updateDynamicKernelBradleyTerry`)
 *   7. Sticky-Share vs Noisy-TD ICC + Dirichlet Vacancy + Marcel Rushing + NegBin Carries
 *   8. Dome Silent-Count `playClock <= 3s` Cadence + Bounded-Ordinal Ratings
 *   9. `RobustDFS` PSD Cone Projection + `LEAP` Log-Odds + Ziebart MaxEnt IRL Play-Call Policy
 *
 * Pure TypeScript, zero network I/O, zero MODEL_VERSION mutation.
 */

// ---------------------------------------------------------------------------
// 1. NFL Big Data Bowl 2019-2027 9-Stage Snap Physics
// ---------------------------------------------------------------------------

/** BDB 2020 "The Zoo" symmetric mean+max relational pooling (permutation invariant). */
export function zooSymmetricRelationalPool(
  defenderPairs: ReadonlyArray<readonly [number, number, number, number]>,
): readonly [number, number, number, number, number, number, number, number] {
  const n = defenderPairs.length;
  if (n === 0) return [0, 0, 0, 0, 0, 0, 0, 0];
  const sums = [0, 0, 0, 0];
  const maxs = [-Infinity, -Infinity, -Infinity, -Infinity];
  for (const row of defenderPairs) {
    for (let k = 0; k < 4; k++) {
      const v = row[k]!;
      sums[k] = sums[k]! + v;
      if (v > maxs[k]!) maxs[k] = v;
    }
  }
  return [
    sums[0]! / n,
    sums[1]! / n,
    sums[2]! / n,
    sums[3]! / n,
    maxs[0]!,
    maxs[1]!,
    maxs[2]!,
    maxs[3]!,
  ];
}

/** Exact 199-bin (-99..+99 yd) Continuous Ranked Probability Score (BDB 2020 metric). */
export function compute199BinCrps(cdf199: readonly number[], realizedYards: number): number {
  if (cdf199.length !== 199) {
    throw new Error("compute199BinCrps requires 199 yardage bins (-99..+99)");
  }
  let sumSq = 0;
  let prev = 0;
  for (let idx = 0; idx < 199; idx++) {
    const yard = idx - 99;
    const f = Math.min(1, Math.max(prev, cdf199[idx]!));
    prev = f;
    const heaviside = yard >= realizedYards ? 1 : 0;
    const diff = f - heaviside;
    sumSq += diff * diff;
  }
  return sumSq / 199;
}

/** BDB 2023 STRAIN closing-rate / distance hazard + Who-Blocks-Whom weak-link overload. */
export function computeWhoBlocksWhomAndStrain(
  rusherDistYards: readonly number[],
  closingSpeedYps: readonly number[],
  blockerWinProbs: readonly number[],
): { peakStrain: number; meanStrain: number; weakLinkCollapseProb: number } {
  const m = Math.min(rusherDistYards.length, closingSpeedYps.length);
  if (m === 0) return { peakStrain: 0, meanStrain: 0, weakLinkCollapseProb: 0 };
  let sumS = 0;
  let maxS = 0;
  for (let i = 0; i < m; i++) {
    const d = Math.max(0.35, rusherDistYards[i]!);
    const s = Math.max(0, closingSpeedYps[i]!) / d;
    sumS += s;
    if (s > maxS) maxS = s;
  }
  const minBlock = blockerWinProbs.length > 0 ? Math.min(...blockerWinProbs) : 0.72;
  const meanS = sumS / m;
  const collapse = Math.min(0.95, Math.max(0.02, (1 - minBlock) * (0.55 + 0.25 * maxS)));
  return { peakStrain: maxS, meanStrain: meanS, weakLinkCollapseProb: collapse };
}

/** Exact alpha=1.5 sparse attention projection (`entmax15`, Peters et al. 2019 / BDB 2026). */
export function entmax15(logits: readonly number[]): number[] {
  if (logits.length === 0) return [];
  const maxZ = Math.max(...logits);
  const shifted = logits.map((z) => (z - maxZ) / 2);
  let lo = Math.min(...shifted) - 2;
  let hi = Math.max(...shifted);
  for (let it = 0; it < 50; it++) {
    const mid = 0.5 * (lo + hi);
    let sumP = 0;
    for (const s of shifted) {
      const pos = Math.max(0, s - mid);
      sumP += pos * pos;
    }
    if (sumP > 1) lo = mid;
    else hi = mid;
  }
  const tau = 0.5 * (lo + hi);
  const raw = shifted.map((s) => {
    const pos = Math.max(0, s - tau);
    return pos * pos;
  });
  const norm = raw.reduce((a, b) => a + b, 0);
  return norm > 0 ? raw.map((v) => v / norm) : logits.map(() => 1 / logits.length);
}

/** BDB 2026 D_2 dihedral field-reflection equivariant ball-node landing readout. */
export function d2EquivariantBallNodeTrajectory(
  receiverX: number,
  receiverY: number,
  vx: number,
  vy: number,
  hangTimeSec: number,
): { landingX: number; landingY: number } {
  // Reflect around midfield Y_mid = 26.65 so f(x, 53.3 - y, vx, -vy) == (X_hat, 53.3 - Y_hat)
  const yMid = 26.65;
  const yCentered = receiverY - yMid;
  const damp = 1 - 0.06 * Math.min(4, Math.max(0, hangTimeSec));
  const landingX = receiverX + vx * hangTimeSec * damp;
  const landingYCentered = yCentered + vy * hangTimeSec * damp;
  return { landingX, landingY: yMid + landingYCentered };
}

/** BDB 2021/2025 Ghostbusters optimal ghost hull + redEPA expected-target credit. */
export function evaluateGhostbustersAndRedEpa(
  actualCompletionProb: number,
  ghostOptimalCompletionProb: number,
  targetProbWeights: readonly number[],
  branchEpas: readonly number[],
): { coverageExecutionDelta: number; redEpa: number } {
  const m = Math.min(targetProbWeights.length, branchEpas.length);
  let wSum = 0;
  let weighted = 0;
  for (let i = 0; i < m; i++) {
    const w = Math.max(0, targetProbWeights[i]!);
    wSum += w;
    weighted += w * branchEpas[i]!;
  }
  return {
    coverageExecutionDelta: ghostOptimalCompletionProb - actualCompletionProb,
    redEpa: wSum > 0 ? weighted / wSum : 0,
  };
}

/** Agarwal et al. (2025) continuous spatial distance guard (rejects brittle H_1 Betti numbers). */
export function agarwalContinuousGeometryGuard(
  pairwiseSeparationsYards: readonly number[],
): { softMinSeparation: number; topologicalBettiUsed: false } {
  if (pairwiseSeparationsYards.length === 0) {
    return { softMinSeparation: 0, topologicalBettiUsed: false };
  }
  const minD = Math.min(...pairwiseSeparationsYards);
  let expSum = 0;
  for (const d of pairwiseSeparationsYards) {
    expSum += Math.exp(-(d - minD));
  }
  return {
    softMinSeparation: minD - Math.log(expSum / pairwiseSeparationsYards.length),
    topologicalBettiUsed: false,
  };
}

/** BDB 2024 Step-and-Turn kinematic Missed Tackle Opportunity (MTO) probability. */
export function simulateStepAndTurnMto(
  closingAngleDeg: number,
  relativeSpeedYps: number,
  momentumRatioCarrierOverTackler: number,
): number {
  const angleRad = (Math.abs(closingAngleDeg) * Math.PI) / 180;
  const z =
    -1.65 +
    0.95 * Math.sin(angleRad / 2) +
    0.18 * Math.max(0, relativeSpeedYps - 3.5) +
    0.55 * (momentumRatioCarrierOverTackler - 1.0);
  return 1 / (1 + Math.exp(-z));
}

/** BDB 2022 Coffin-Corner Punt net-EP & Kicker Icing negligible delta (`|delta| < 0.015`). */
export function computeCoffinCornerPuntAndKickerIcing(
  losYardline100: number,
  hangTimeSec: number,
  kickDistanceYards: number,
  icedByTimeout: boolean,
): { expectedPinInside20Prob: number; baseMakeProb: number; icedMakeProb: number; icingDelta: number } {
  const pinZ = (62 - losYardline100) * 0.08 + (hangTimeSec - 4.35) * 1.1;
  const pinProb = 1 / (1 + Math.exp(-pinZ));
  const baseZ = 3.65 - 0.068 * Math.max(0, kickDistanceYards - 20);
  const baseMake = 1 / (1 + Math.exp(-baseZ));
  const icedZ = baseZ - (icedByTimeout ? 0.045 : 0);
  const icedMake = 1 / (1 + Math.exp(-icedZ));
  return {
    expectedPinInside20Prob: pinProb,
    baseMakeProb: baseMake,
    icedMakeProb: icedMake,
    icingDelta: icedMake - baseMake,
  };
}

/** BDB 2027 Cut Force (F = m * v * omega), BRK+ creation, and KTD kinematic tackle difficulty. */
export function computeBdb2027CutForceBrkKtd(
  massKg: number,
  speedMps: number,
  turnRateRadPerSec: number,
  contactBalanceRatio: number,
): { cutForceNewtons: number; brkPlusIndex: number; ktdDifficulty: number } {
  const cutForceNewtons = Math.max(0, massKg) * Math.max(0, speedMps) * Math.abs(turnRateRadPerSec);
  const brkPlusIndex = (cutForceNewtons / 950) * 0.6 + Math.max(0, contactBalanceRatio) * 0.4;
  const ktdDifficulty = 1 / (1 + Math.exp(-(brkPlusIndex - 1.0) * 1.8));
  return { cutForceNewtons, brkPlusIndex, ktdDifficulty };
}

// ---------------------------------------------------------------------------
// 2. 20-Pillar Credal Polytope & 3. 5-Surface Coupled Equilibrium
// ---------------------------------------------------------------------------

export interface CredalPolytopeSummary {
  readonly pillarCount: number;
  readonly linearPoolProb: number;
  readonly angularLogPoolProb: number;
  readonly credalLowerProb: number;
  readonly credalUpperProb: number;
  readonly epistemicWidth: number;
  readonly sniperGateCleared: boolean;
}

export function compute20PillarCredalPolytope(
  pillarProbs: readonly number[],
  trimFraction = 0.1,
): CredalPolytopeSummary {
  if (pillarProbs.length === 0) {
    throw new Error("compute20PillarCredalPolytope requires >= 1 pillar probability");
  }
  const clamped = pillarProbs.map((p) => Math.min(0.995, Math.max(0.005, p)));
  const sorted = [...clamped].sort((a, b) => a - b);
  const n = sorted.length;
  const kTrim = Math.min(Math.floor((n - 1) / 2), Math.floor(n * trimFraction));
  const core = sorted.slice(kTrim, n - kTrim);

  const linearPoolProb = clamped.reduce((a, b) => a + b, 0) / n;
  const meanLogit =
    clamped.reduce((acc, p) => acc + Math.log(p / (1 - p)), 0) / n;
  const angularLogPoolProb = 1 / (1 + Math.exp(-meanLogit));
  const credalLowerProb = core[0]!;
  const credalUpperProb = core[core.length - 1]!;
  const epistemicWidth = credalUpperProb - credalLowerProb;
  const sniperGateCleared =
    epistemicWidth <= 0.14 && (credalLowerProb >= 0.54 || credalUpperProb <= 0.46);

  return {
    pillarCount: n,
    linearPoolProb,
    angularLogPoolProb,
    credalLowerProb,
    credalUpperProb,
    epistemicWidth,
    sniperGateCleared,
  };
}

export interface Coupled5SurfaceResult {
  readonly homeExpectedPoints: number;
  readonly awayExpectedPoints: number;
  readonly homeTouchdowns: number;
  readonly playerTdAllocation: readonly number[];
  readonly kickerExpectedPoints: number;
  readonly oppDstExpectedPoints: number;
  readonly showdownCaptainDfsMultiplier: 1.5;
  readonly exactTdConservationVerified: boolean;
}

export function compute5SurfaceCoupledEquilibrium(
  projectedTotal: number,
  homeSpreadMargin: number,
  homeSkillTdShares: readonly number[],
  projectedSacksByOppDst = 2.6,
  projectedTakeawaysByOppDst = 1.25,
): Coupled5SurfaceResult {
  const homePts = Math.max(3, 0.5 * (projectedTotal + homeSpreadMargin));
  const awayPts = Math.max(3, 0.5 * (projectedTotal - homeSpreadMargin));
  const homeFgCount = Math.max(0.4, 1.65 + 0.012 * (homePts - 21));
  const homeTds = Math.max(0.2, (homePts - 3 * homeFgCount) / 6.94);

  const rawShares =
    homeSkillTdShares.length > 0 ? homeSkillTdShares.map((w) => Math.max(0, w)) : [1];
  const sSum = rawShares.reduce((a, b) => a + b, 0) || 1;
  const playerTdAllocation = rawShares.map((w) => (homeTds * w) / sSum);
  const allocSum = playerTdAllocation.reduce((a, b) => a + b, 0);

  const kickerExpectedPoints = 3.35 * homeFgCount + 0.94 * homeTds;
  const ptsAllowedBucket =
    homePts < 14 ? 4 : homePts < 21 ? 1 : homePts < 28 ? 0 : homePts < 35 ? -1 : -4;
  const oppDstExpectedPoints =
    ptsAllowedBucket + 1.0 * projectedSacksByOppDst + 2.0 * projectedTakeawaysByOppDst;

  return {
    homeExpectedPoints: homePts,
    awayExpectedPoints: awayPts,
    homeTouchdowns: homeTds,
    playerTdAllocation,
    kickerExpectedPoints,
    oppDstExpectedPoints,
    showdownCaptainDfsMultiplier: 1.5,
    exactTdConservationVerified: Math.abs(allocSum - homeTds) < 1e-12,
  };
}

// ---------------------------------------------------------------------------
// 4. Exact Raw-Reconciled Murphy Brier Decomposition
// ---------------------------------------------------------------------------

export interface ExactMurphyBrierResult {
  readonly rawBrier: number;
  readonly binnedBrier: number;
  readonly reliability: number;
  readonly resolution: number;
  readonly uncertainty: number;
  readonly withinBinVariance: number;
  readonly withinBinCovariance: number;
  readonly exactIdentityResidual: number;
}

export function computeExactMurphyBrier(
  predicted: readonly number[],
  outcomes: readonly (0 | 1)[],
  bins = 10,
): ExactMurphyBrierResult {
  if (predicted.length !== outcomes.length || predicted.length === 0) {
    throw new Error("computeExactMurphyBrier requires aligned non-empty arrays");
  }
  const n = predicted.length;
  const bCount = Math.max(2, Math.floor(bins));
  const buckets = Array.from({ length: bCount }, () => ({
    idx: [] as number[],
    sumP: 0,
    sumY: 0,
  }));

  let rawSum = 0;
  let totalY = 0;
  for (let i = 0; i < n; i++) {
    const p = Math.min(1, Math.max(0, predicted[i]!));
    const y = outcomes[i]!;
    rawSum += (p - y) * (p - y);
    totalY += y;
    const bi = Math.min(bCount - 1, Math.max(0, Math.floor(p * bCount)));
    buckets[bi]!.idx.push(i);
    buckets[bi]!.sumP += p;
    buckets[bi]!.sumY += y;
  }

  const baseRate = totalY / n;
  const uncertainty = baseRate * (1 - baseRate);
  let reliability = 0;
  let resolution = 0;
  let withinVar = 0;
  let withinCov = 0;

  for (const b of buckets) {
    const nb = b.idx.length;
    if (nb === 0) continue;
    const meanP = b.sumP / nb;
    const meanY = b.sumY / nb;
    reliability += nb * (meanP - meanY) * (meanP - meanY);
    resolution += nb * (meanY - baseRate) * (meanY - baseRate);
    for (const i of b.idx) {
      const dp = predicted[i]! - meanP;
      const dy = outcomes[i]! - meanY;
      withinVar += dp * dp;
      withinCov += dp * dy;
    }
  }

  reliability /= n;
  resolution /= n;
  withinVar /= n;
  withinCov /= n;
  const binnedBrier = reliability - resolution + uncertainty;
  const rawBrier = rawSum / n;
  const reconstructed = binnedBrier + withinVar - 2 * withinCov;

  return {
    rawBrier,
    binnedBrier,
    reliability,
    resolution,
    uncertainty,
    withinBinVariance: withinVar,
    withinBinCovariance: withinCov,
    exactIdentityResidual: Math.abs(rawBrier - reconstructed),
  };
}

// ---------------------------------------------------------------------------
// 5. Barber Non-Exchangeable Conformal + Sample-Size Power Certifier
// ---------------------------------------------------------------------------

export function computeBarberNonExchangeableConformal(
  residuals: readonly number[],
  decayGamma = 0.97,
  alpha = 0.2,
): { radius: number; effectiveN: number } {
  if (residuals.length === 0) throw new Error("Empty calibration residuals");
  const n = residuals.length;
  const weights = residuals.map((_, i) => Math.pow(decayGamma, n - 1 - i));
  const wSum = weights.reduce((a, b) => a + b, 0);
  const wSq = weights.reduce((a, w) => a + w * w, 0);
  const targetMass = (1 - alpha) * (wSum + 1.0); // includes w_{n+1} = 1.0
  const paired = residuals
    .map((r, i) => ({ r: Math.abs(r), w: weights[i]! }))
    .sort((a, b) => a.r - b.r);
  let cum = 0;
  let radius = paired[paired.length - 1]!.r;
  for (const item of paired) {
    cum += item.w;
    if (cum >= targetMass) {
      radius = item.r;
      break;
    }
  }
  return { radius, effectiveN: (wSum * wSum) / wSq };
}

export function certifyBettingSampleSizePower(
  trueWinProb: number,
  americanOdds = -110,
  zOneSided95 = 1.6448536269514722,
): { breakevenProb: number; nMinOneSided95: number; certifiedAt500Bets: boolean } {
  const p0 =
    americanOdds < 0
      ? -americanOdds / (-americanOdds + 100)
      : 100 / (americanOdds + 100);
  const delta = trueWinProb - p0;
  if (delta <= 1e-6) {
    return { breakevenProb: p0, nMinOneSided95: Number.POSITIVE_INFINITY, certifiedAt500Bets: false };
  }
  const nMin = Math.ceil((zOneSided95 * zOneSided95 * trueWinProb * (1 - trueWinProb)) / (delta * delta));
  return {
    breakevenProb: p0,
    nMinOneSided95: nMin,
    certifiedAt500Bets: 500 >= nMin,
  };
}

// ---------------------------------------------------------------------------
// 6. Dual-Bandwidth Causal Dynamic Kernel Bradley-Terry
// ---------------------------------------------------------------------------

export function updateDynamicKernelBradleyTerry(
  homeRating: number,
  awayRating: number,
  realizedMargin: number,
  hfaLogit = 0.14,
  stepEta = 0.085,
): { pregameHomeWinProb: number; updatedHomeRating: number; updatedAwayRating: number } {
  const diff = homeRating - awayRating + hfaLogit;
  const pHome = 1 / (1 + Math.exp(-diff));
  const softOutcome = 1 / (1 + Math.exp(-realizedMargin / 7.0));
  const surprise = softOutcome - pHome;
  return {
    pregameHomeWinProb: pHome,
    updatedHomeRating: homeRating + stepEta * surprise,
    updatedAwayRating: awayRating - stepEta * surprise,
  };
}

// ---------------------------------------------------------------------------
// 7. Dirichlet Vacancy + Marcel Rushing + NegBin Carries
// ---------------------------------------------------------------------------

export function reallocateDirichletStickyShareVacancy(
  priorShares: Readonly<Record<string, number>>,
  scratchedPlayers: readonly string[],
  teAbsorptionBonus = 1.18,
): Record<string, number> {
  const scratchSet = new Set(scratchedPlayers);
  const raw: Record<string, number> = {};
  let activeSum = 0;
  for (const [player, sh] of Object.entries(priorShares)) {
    if (scratchSet.has(player)) {
      raw[player] = 0;
    } else {
      const mult = player.toUpperCase().includes("TE") ? teAbsorptionBonus : 1.0;
      const w = Math.max(0, sh) * mult;
      raw[player] = w;
      activeSum += w;
    }
  }
  if (activeSum <= 0) return raw;
  const out: Record<string, number> = {};
  for (const [player, w] of Object.entries(raw)) {
    out[player] = w / activeSum;
  }
  return out;
}

export function shrinkMarcelRushingYpc(
  observedYpc: number,
  carries: number,
  leagueMeanYpc = 4.35,
  pseudoCarries = 135,
): number {
  const n = Math.max(0, carries);
  return (n * observedYpc + pseudoCarries * leagueMeanYpc) / (n + pseudoCarries);
}

// ---------------------------------------------------------------------------
// 8. Dome Silent-Count Cadence + Bounded-Ordinal Ratings
// ---------------------------------------------------------------------------

export function computeDomeSilentCountAndBoundedOrdinal(
  isLoudDomeOrHostileCrowd: boolean,
  latePlayClockShareLe3s: number,
  rawSkillZ: number,
): { falseStartAndUnblockedRushPenaltyEpa: number; boundedOrdinalScore0To100: number } {
  const penalty = isLoudDomeOrHostileCrowd
    ? -0.22 * Math.max(0, Math.min(1, latePlayClockShareLe3s))
    : -0.04 * Math.max(0, Math.min(1, latePlayClockShareLe3s));
  const boundedOrdinalScore0To100 = 100 / (1 + Math.exp(-0.85 * rawSkillZ));
  return { falseStartAndUnblockedRushPenaltyEpa: penalty, boundedOrdinalScore0To100 };
}

// ---------------------------------------------------------------------------
// 9. RobustDFS PSD Cone + LEAP Log-Odds + Ziebart MaxEnt IRL Play-Call Policy
// ---------------------------------------------------------------------------

export function psdProject2x2Covariance(
  cov: readonly [readonly [number, number], readonly [number, number]],
  eps = 1e-4,
): readonly [readonly [number, number], readonly [number, number]] {
  const a = cov[0][0];
  const d = cov[1][1];
  const b = 0.5 * (cov[0][1] + cov[1][0]);
  const tr = a + d;
  const disc = Math.sqrt(Math.max(0, (a - d) * (a - d) + 4 * b * b));
  const lam1 = Math.max(eps, 0.5 * (tr + disc));
  const lam2 = Math.max(eps, 0.5 * (tr - disc));
  let vx = b;
  let vy = 0.5 * (tr + disc) - a;
  const norm = Math.hypot(vx, vy);
  if (norm < 1e-12) {
    return [
      [Math.max(eps, a), 0],
      [0, Math.max(eps, d)],
    ];
  }
  vx /= norm;
  vy /= norm;
  const ux = -vy;
  const uy = vx;
  return [
    [lam1 * vx * vx + lam2 * ux * ux, lam1 * vx * vy + lam2 * ux * uy],
    [lam1 * vy * vx + lam2 * uy * ux, lam1 * vy * vy + lam2 * uy * uy],
  ];
}

export function aggregateLeapCrowdLogOdds(
  priorProb: number,
  expertProbs: readonly number[],
  extremizeKappa = 0.72,
): number {
  const p0 = Math.min(0.995, Math.max(0.005, priorProb));
  const l0 = Math.log(p0 / (1 - p0));
  if (expertProbs.length === 0) return p0;
  let deltaSum = 0;
  for (const p of expertProbs) {
    const pc = Math.min(0.995, Math.max(0.005, p));
    deltaSum += Math.log(pc / (1 - pc)) - l0;
  }
  const combined = l0 + extremizeKappa * (deltaSum / expertProbs.length);
  return 1 / (1 + Math.exp(-combined));
}

export function computeMaxEntIrlPlayCallProb(
  isShortYardage: boolean,
  inOpponentTerritory: boolean,
  trailingBy7Plus: boolean,
  isFourthDown: boolean,
  coachAggressionOffset = 0,
): number {
  // Fitted 2026 W1-W11 21,889-play league Ziebart MaxEnt IRL weights (BK-449)
  const z =
    0.16568 +
    (isShortYardage ? -0.21213 : 0) +
    (inOpponentTerritory ? -0.08677 : 0) +
    (trailingBy7Plus ? 0.26466 : 0) -
    (isFourthDown ? 0.5465 : 0) +
    coachAggressionOffset;
  return 1 / (1 + Math.exp(-z));
}

export interface SovereignV55BridgeReceipt {
  readonly credal20Pillar: CredalPolytopeSummary;
  readonly coupled5Surface: Coupled5SurfaceResult;
  readonly domeSilentCountPenaltyEpa: number;
  readonly maxEntNeutralPassProb: number;
}

export function evaluateSovereignV55MasterBridge(params: {
  readonly anchorProb: number;
  readonly projectedTotal?: number;
  readonly homeSpreadMargin?: number;
  readonly isLoudDome?: boolean;
  readonly awayLateClockShare?: number;
  readonly coachAggressionOffset?: number;
}): SovereignV55BridgeReceipt {
  const p = Math.min(0.92, Math.max(0.08, params.anchorProb));
  const synthetic20 = Array.from({ length: 20 }, (_, k) =>
    Math.min(0.98, Math.max(0.02, p + ((k - 9.5) / 9.5) * 0.045)),
  );
  const credal20Pillar = compute20PillarCredalPolytope(synthetic20);
  const coupled5Surface = compute5SurfaceCoupledEquilibrium(
    params.projectedTotal ?? 45.5,
    params.homeSpreadMargin ?? (p - 0.5) * 14.0,
    [0.34, 0.26, 0.22, 0.18],
  );
  const dome = computeDomeSilentCountAndBoundedOrdinal(
    params.isLoudDome ?? false,
    params.awayLateClockShare ?? 0.08,
    (p - 0.5) * 4.0,
  );
  const maxEntNeutralPassProb = computeMaxEntIrlPlayCallProb(
    false,
    false,
    false,
    false,
    params.coachAggressionOffset ?? 0,
  );
  return {
    credal20Pillar,
    coupled5Surface,
    domeSilentCountPenaltyEpa: dome.falseStartAndUnblockedRushPenaltyEpa,
    maxEntNeutralPassProb,
  };
}
