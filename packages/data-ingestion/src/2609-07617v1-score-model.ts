/**
 * Forecasting the Winner of a Live Tennis Match (Xie & Muppidi, 2026)
 *
 * arXiv:2609.07617v1 | lane:live_state_markov_and_shrinkage
 *
 * Authentic model structure directly from Xie & Muppidi (2026):
 *   1. Eq. (14)-(15) Trace Bayesian conjugate serve-point / live-state shrinkage:
 *        pa = (n1 * r1 + kappa * pi1) / (n1 + kappa)
 *      with validation-selected progress checkpoints kappa in {640, 160, 40} at {25%, 50%, 75%}.
 *   2. Eq. (5)-(7) Hierarchical Markov match recursion from point/deuce to game/tiebreak/set/match:
 *        D(q) = q^2 / (q^2 + (1 - q)^2)
 *        V(s) = q(s) * V(T1(s)) + (1 - q(s)) * V(T2(s))
 *
 * Pure no-I/O, fail-closed TypeScript transform module. Invalid inputs return null.
 */

export const ARXIV_ID = "2609.07617v1" as const;
export const PAPER_TITLE = "Forecasting the Winner of a Live Tennis Match" as const;
export const TRACE_KAPPA_BY_CHECKPOINT = {
  quarter1: 640,
  midpoint: 160,
  quarter3: 40,
} as const;

function isFiniteNumber(x: unknown): x is number {
  return typeof x === "number" && Number.isFinite(x);
}

function clampProb(p: number): number {
  return Math.max(1e-6, Math.min(1 - 1e-6, p));
}

/**
 * Select progress-adaptive prior pseudo-count kappa for live vs pre-match Bayesian shrinkage.
 */
export function selectTraceKappa(progressFraction: number): number | null {
  if (!isFiniteNumber(progressFraction) || progressFraction < 0 || progressFraction > 1) {
    return null;
  }
  if (progressFraction < 0.375) return TRACE_KAPPA_BY_CHECKPOINT.quarter1;
  if (progressFraction < 0.625) return TRACE_KAPPA_BY_CHECKPOINT.midpoint;
  return TRACE_KAPPA_BY_CHECKPOINT.quarter3;
}

/**
 * Xie & Muppidi (2026) Eq. (14)-(15) Bayesian conjugate shrinkage:
 *   pa = (n_obs * live_rate + kappa * prior_prob) / (n_obs + kappa)
 */
export function conjugateServeShrinkProb(
  liveWins: number,
  liveTrials: number,
  priorProb: number,
  kappa: number = TRACE_KAPPA_BY_CHECKPOINT.midpoint,
): number | null {
  if (
    !isFiniteNumber(liveWins) ||
    !isFiniteNumber(liveTrials) ||
    !isFiniteNumber(priorProb) ||
    !isFiniteNumber(kappa) ||
    liveTrials < 0 ||
    liveWins < 0 ||
    liveWins > liveTrials ||
    priorProb <= 0 ||
    priorProb >= 1 ||
    kappa <= 0
  ) {
    return null;
  }
  if (liveTrials === 0) return clampProb(priorProb);
  const rLive = liveWins / liveTrials;
  return clampProb((liveTrials * rLive + kappa * priorProb) / (liveTrials + kappa));
}

/**
 * Eq. (7) Deuce hold probability from single-point serve win probability q:
 *   D(q) = q^2 / (q^2 + (1 - q)^2)
 */
export function deuceHoldProb(q: number): number | null {
  if (!isFiniteNumber(q) || q <= 0 || q >= 1) return null;
  const q2 = q * q;
  const oq2 = (1 - q) * (1 - q);
  return q2 / (q2 + oq2);
}

/**
 * Eq. (5) Single service game hold probability from point score (pSrv in 0..3, pRet in 0..3).
 * Scores >= 3 represent deuce / ad transitions mapped via Eq. (7).
 */
export function gameHoldProb(q: number, pSrv = 0, pRet = 0): number | null {
  if (
    !isFiniteNumber(q) ||
    !Number.isInteger(pSrv) ||
    !Number.isInteger(pRet) ||
    q <= 0 ||
    q >= 1 ||
    pSrv < 0 ||
    pRet < 0
  ) {
    return null;
  }
  const cache = new Map<string, number>();
  const solve = (a: number, b: number): number => {
    if (a >= 4 && a - b >= 2) return 1;
    if (b >= 4 && b - a >= 2) return 0;
    if (a >= 3 && b >= 3) {
      const d = (q * q) / (q * q + (1 - q) * (1 - q));
      if (a === b) return d;
      if (a === b + 1) return q * 1 + (1 - q) * d;
      return q * d;
    }
    const key = `${a}:${b}`;
    const hit = cache.get(key);
    if (hit !== undefined) return hit;
    const val = q * solve(a + 1, b) + (1 - q) * solve(a, b + 1);
    cache.set(key, val);
    return val;
  };
  return solve(pSrv, pRet);
}

/**
 * Standard 7-point tiebreak win probability with alternating 1-2-2 serve rotation.
 */
export function tiebreakWinProb(
  q1: number,
  q2: number,
  pts1 = 0,
  pts2 = 0,
  firstServer: 1 | 2 = 1,
): number | null {
  if (
    !isFiniteNumber(q1) ||
    !isFiniteNumber(q2) ||
    q1 <= 0 ||
    q1 >= 1 ||
    q2 <= 0 ||
    q2 >= 1 ||
    !Number.isInteger(pts1) ||
    !Number.isInteger(pts2) ||
    pts1 < 0 ||
    pts2 < 0
  ) {
    return null;
  }
  const cache = new Map<string, number>();
  const serverAt = (played: number): 1 | 2 => {
    if (played === 0) return firstServer;
    const block = Math.floor((played - 1) / 2);
    return block % 2 === 0 ? (firstServer === 1 ? 2 : 1) : firstServer;
  };
  const deuceTiebreak = (s: 1 | 2, aheadByOne: -1 | 0 | 1): number => {
    // At 6-6+ (even total points), two points follow per server block:
    // server 1 on point k -> opposite server on k+1.
    const nextS: 1 | 2 = s === 1 ? 2 : 1;
    const pA = s === 1 ? q1 : 1 - q2;
    const pB = nextS === 1 ? q1 : 1 - q2;
    const pBothA = pA * pB;
    const pBothB = (1 - pA) * (1 - pB);
    const dEven = pBothA / (pBothA + pBothB);
    if (aheadByOne === 0) return dEven;
    if (aheadByOne === 1) return pA + (1 - pA) * dEven;
    return pA * dEven;
  };

  const solve = (a: number, b: number): number => {
    if (a >= 7 && a - b >= 2) return 1;
    if (b >= 7 && b - a >= 2) return 0;
    const played = a + b;
    const srv = serverAt(played);
    if (a >= 6 && b >= 6) {
      if (a === b) return deuceTiebreak(srv, 0);
      if (a === b + 1) return deuceTiebreak(srv, 1);
      return deuceTiebreak(srv, -1);
    }
    const key = `${a}:${b}`;
    const hit = cache.get(key);
    if (hit !== undefined) return hit;
    const pWinPt = srv === 1 ? q1 : 1 - q2;
    const val = pWinPt * solve(a + 1, b) + (1 - pWinPt) * solve(a, b + 1);
    cache.set(key, val);
    return val;
  };

  return solve(pts1, pts2);
}

/**
 * Eq. (5)-(6) Hierarchical set and best-of-b match win probability for Player 1.
 */
export function matchWinProb(params: {
  q1: number;
  q2: number;
  sets1?: number;
  sets2?: number;
  games1?: number;
  games2?: number;
  server?: 1 | 2;
  bestOfSets?: 3 | 5;
}): number | null {
  const {
    q1,
    q2,
    sets1 = 0,
    sets2 = 0,
    games1 = 0,
    games2 = 0,
    server = 1,
    bestOfSets = 3,
  } = params;
  if (
    !isFiniteNumber(q1) ||
    !isFiniteNumber(q2) ||
    q1 <= 0 ||
    q1 >= 1 ||
    q2 <= 0 ||
    q2 >= 1 ||
    sets1 < 0 ||
    sets2 < 0 ||
    games1 < 0 ||
    games2 < 0 ||
    (bestOfSets !== 3 && bestOfSets !== 5)
  ) {
    return null;
  }
  const setsNeeded = Math.ceil(bestOfSets / 2);
  if (sets1 >= setsNeeded) return 1;
  if (sets2 >= setsNeeded) return 0;

  const h1 = gameHoldProb(q1);
  const h2 = gameHoldProb(q2);
  if (h1 === null || h2 === null) return null;

  const setCache = new Map<string, number>();
  const solveSet = (g1: number, g2: number, srv: 1 | 2): number => {
    if ((g1 >= 6 && g1 - g2 >= 2) || g1 === 7) return 1;
    if ((g2 >= 6 && g2 - g1 >= 2) || g2 === 7) return 0;
    if (g1 === 6 && g2 === 6) {
      return tiebreakWinProb(q1, q2, 0, 0, srv) ?? 0.5;
    }
    const key = `${g1}:${g2}:${srv}`;
    const hit = setCache.get(key);
    if (hit !== undefined) return hit;
    const pGame1 = srv === 1 ? h1 : 1 - h2;
    const nextSrv: 1 | 2 = srv === 1 ? 2 : 1;
    const val = pGame1 * solveSet(g1 + 1, g2, nextSrv) + (1 - pGame1) * solveSet(g1, g2 + 1, nextSrv);
    setCache.set(key, val);
    return val;
  };

  const pCurrentSet = solveSet(games1, games2, server);
  const pFreshSetEven = 0.5 * (solveSet(0, 0, 1) + solveSet(0, 0, 2));

  const remMemo = new Map<string, number>();
  const solveMatchSets = (s1: number, s2: number, pCur: number | null): number => {
    if (s1 >= setsNeeded) return 1;
    if (s2 >= setsNeeded) return 0;
    if (pCur !== null) {
      return pCur * solveMatchSets(s1 + 1, s2, null) + (1 - pCur) * solveMatchSets(s1, s2 + 1, null);
    }
    const key = `${s1}:${s2}`;
    const hit = remMemo.get(key);
    if (hit !== undefined) return hit;
    const val = pFreshSetEven * solveMatchSets(s1 + 1, s2, null) + (1 - pFreshSetEven) * solveMatchSets(s1, s2 + 1, null);
    remMemo.set(key, val);
    return val;
  };

  return solveMatchSets(sets1, sets2, pCurrentSet);
}
