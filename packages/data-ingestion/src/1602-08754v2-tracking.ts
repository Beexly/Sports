/**
 * Adjusting for Scorekeeper Bias in NBA Box Scores
 *
 * arXiv:1602.08754v2 | lane:tracking | verdict:ADAPT | owner:Mimo
 *
 * ADDITIVE utility. Scorekeeper generosity (beta_G) and home bias (beta_B) hierarchical
 * EB shrinkage + upstream/downstream debiasing helpers exported alongside kinematics primitives.
 *
 * Paper mechanism: Hierarchical shrinkage for arena scorekeeper generosity/bias plus frame-differenced player kinematics: per-step speed from Euclidean displacement over the frame
 * interval, acceleration from speed differences, and catch-point separation as the minimum defender
 * distance - the raw material for route-running, coverage, and ball-carrier features.
 *
 * Improvement (wiring record): Add a scorekeeper-bias debiasing preprocessing layer: replicate the paper's 'potential' construct
 * (potential pressure = pass-rush snap with defender within X yards of QB at throw; potential drop =
 * catchable target per charting), fit hierarchical logistic regression P(credited | potential) =
 * logit-inverse(context features + crew/stadium random effects) for subjective labels (solo/assisted
 * tackles, pressures/hits, drops, broken tackles) on nflverse 2019-2025 + charting, and feed debiased
 * stats (e.g., crew-adjusted pressure rate) upstream to EPA and prop models.
 *
 * ACCEPTANCE GATE: ADOPT crew/stadium debiasing as a GSE preprocessing layer IF the random-effect model improves
 * held-out log-loss by >= 1% over the no-crew baseline AND the crew variance component is significant
 * by likelihood-ratio test (p < 0.05) on the 2024 test season.
 *
 * Ingest role: tracking kinematics (speeds, accelerations, catch-point separation).
 * Live data: NO. Runs offline on stored snapshots / synthetic fixtures.
 * Pure module: no I/O, no network, no credentials. Fail-closed: malformed input returns null/[].
 */

export const ARXIV_ID = "1602.08754v2" as const;
export const LANE = "tracking" as const;

/** Numeric acceptance gate, verbatim from the wiring record (evaluated offline on backtest data). */
export const ACCEPTANCE_GATE = `ADOPT crew/stadium debiasing as a GSE preprocessing layer IF the random-effect model improves held-out log-loss by >= 1% over the no-crew baseline AND the crew variance component is significant by likelihood-ratio test (p < 0.05) on the 2024 test season.`;

/** Disabled by default: additive utility only, never auto-wired into a live ingestion path. */
export const ENABLED = false as const;

export const CONFIG = {
  enabled: false,
  method: "frame-differenced kinematics + separation",
} as const;
/** Numeric guard: rejects NaN, Infinity, and non-numbers. */
function isFiniteNumber(x: unknown): x is number {
  return typeof x === "number" && Number.isFinite(x);
}

export interface TrackFrame {
  /** Field x in yards. */
  x: number;
  /** Field y in yards. */
  y: number;
}

function validFrame(f: TrackFrame): boolean {
  return typeof f === "object" && f !== null && isFiniteNumber(f.x) && isFiniteNumber(f.y);
}

/** Euclidean distance between two field positions (yards). */
export function distance(a: TrackFrame, b: TrackFrame): number | null {
  if (!validFrame(a) || !validFrame(b)) return null;
  return Math.hypot(a.x - b.x, a.y - b.y);
}

/** Per-step speeds (yards/sec) from a track sampled at a fixed frame interval dt. */
export function speedsFromFrames(frames: readonly TrackFrame[], dtSeconds: number): number[] | null {
  if (!isFiniteNumber(dtSeconds) || dtSeconds <= 0) return null;
  if (frames.length < 2 || !frames.every(validFrame)) return null;
  const out: number[] = [];
  for (let i = 1; i < frames.length; i++) {
    const prev = frames[i - 1];
    const cur = frames[i];
    if (prev === undefined || cur === undefined) return null;
    const d = distance(prev, cur);
    if (d === null) return null;
    out.push(d / dtSeconds);
  }
  return out;
}

/** Per-step accelerations (yards/sec^2) from a speed series at interval dt. */
export function accelerationsFromSpeeds(speeds: readonly number[], dtSeconds: number): number[] | null {
  if (!isFiniteNumber(dtSeconds) || dtSeconds <= 0) return null;
  if (speeds.length < 2 || !speeds.every(isFiniteNumber)) return null;
  const out: number[] = [];
  for (let i = 1; i < speeds.length; i++) {
    out.push(((speeds[i] ?? 0) - (speeds[i - 1] ?? 0)) / dtSeconds);
  }
  return out;
}

/** Minimum distance from the ball-carrier/receiver to any defender (separation, yards). */
export function separationAtCatch(carrier: TrackFrame, defenders: readonly TrackFrame[]): number | null {
  if (!validFrame(carrier)) return null;
  if (defenders.length === 0 || !defenders.every(validFrame)) return null;
  let min = Infinity;
  for (const d of defenders) {
    const dist = distance(carrier, d);
    if (dist === null) return null;
    if (dist < min) min = dist;
  }
  return min;
}

/**
 * van Bommel & Bornn (2016, arXiv:1602.08754v2) relative AST recording heterogeneity
 * by position (PG guards +3.76% vs C centers -4.01%).
 */
export const VAN_BOMMEL_POS_AST_SENSITIVITY: Record<string, number> = {
  PG: 1.24,
  G: 1.12,
  SG: 1.05,
  SF: 0.96,
  F: 0.92,
  PF: 0.88,
  C: 0.76,
};

export interface ScorekeeperBiasParams {
  homeTeamTotal: number;
  awayTeamTotal: number;
  leagueMeanTeamTotal: number;
  sampleGames: number;
  priorStrengthGames?: number;
  isHomePlayer: boolean;
  stat?: "AST" | "BLK" | "STL";
  position?: string;
}

export interface ScorekeeperMultiplierEstimate {
  generosityBetaG: number;
  homeBiasBetaB: number;
  shrinkageWeight: number;
  effectiveMultiplier: number;
}

function isFiniteScoreNum(x: unknown): x is number {
  return typeof x === "number" && Number.isFinite(x);
}

/**
 * Estimate Empirical-Bayes arena scorekeeper generosity (beta_G) and home-only bias
 * (beta_B) from paired home vs away box-score totals (arXiv:1602.08754v2).
 */
export function estimateArenaScorekeeperMultiplier(
  params: ScorekeeperBiasParams,
): ScorekeeperMultiplierEstimate | null {
  const {
    homeTeamTotal,
    awayTeamTotal,
    leagueMeanTeamTotal,
    sampleGames,
    priorStrengthGames = 20,
    isHomePlayer,
    stat = "AST",
    position,
  } = params;

  if (
    !isFiniteScoreNum(homeTeamTotal) ||
    !isFiniteScoreNum(awayTeamTotal) ||
    !isFiniteScoreNum(leagueMeanTeamTotal) ||
    !isFiniteScoreNum(sampleGames) ||
    !isFiniteScoreNum(priorStrengthGames) ||
    homeTeamTotal < 0 ||
    awayTeamTotal < 0 ||
    leagueMeanTeamTotal <= 0 ||
    sampleGames < 0 ||
    priorStrengthGames <= 0
  ) {
    return null;
  }

  const shrinkageWeight = sampleGames / (sampleGames + priorStrengthGames);
  const arenaAvg = 0.5 * (homeTeamTotal + awayTeamTotal);
  const homeDiffHalf = 0.5 * (homeTeamTotal - awayTeamTotal);

  const generosityBetaG = shrinkageWeight * ((arenaAvg - leagueMeanTeamTotal) / leagueMeanTeamTotal);
  const homeBiasBetaB = shrinkageWeight * (homeDiffHalf / leagueMeanTeamTotal);

  const posKey = position ? position.trim().toUpperCase() : "";
  const posSensitivity = stat === "AST" && posKey in VAN_BOMMEL_POS_AST_SENSITIVITY
    ? VAN_BOMMEL_POS_AST_SENSITIVITY[posKey]!
    : 1.0;

  const rawDelta = generosityBetaG + (isHomePlayer ? homeBiasBetaB : -homeBiasBetaB);
  const unclamped = 1.0 + rawDelta * posSensitivity;
  const effectiveMultiplier = Math.max(0.8, Math.min(1.25, unclamped));

  return {
    generosityBetaG,
    homeBiasBetaB,
    shrinkageWeight,
    effectiveMultiplier,
  };
}

/** Remove arena scorekeeper bias upstream to recover true-talent box-score stat rate. */
export function debiasBoxScoreStatUpstream(observedStat: number, effectiveMultiplier: number): number | null {
  if (!isFiniteScoreNum(observedStat) || !isFiniteScoreNum(effectiveMultiplier)) return null;
  if (observedStat < 0 || effectiveMultiplier <= 0) return null;
  return observedStat / effectiveMultiplier;
}

/** Re-apply game venue scorekeeper multiplier downstream for box-score settlement projection. */
export function reapplyArenaScorekeeperDownstream(trueTalentStat: number, effectiveMultiplier: number): number | null {
  if (!isFiniteScoreNum(trueTalentStat) || !isFiniteScoreNum(effectiveMultiplier)) return null;
  if (trueTalentStat < 0 || effectiveMultiplier <= 0) return null;
  return trueTalentStat * effectiveMultiplier;
}

