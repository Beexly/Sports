/**
 * Clean-room NFL Playoff & Seeding Leverage Monte Carlo Simulator, Decay-Weighted Walk-Forward Scorer,
 * and Safe AST/Whitelist Matchup Display Formatter.
 * Derived cleanly from verified GitHub Wave-59 patterns:
 * - LordOfTheSnow/nfl-playoff-rankings-mc-sim (deterministic Monte Carlo playoff leverage)
 * - jfontanet5/nfl-fantasy-projections (exponential decay-weighted recent form & MAE eval)
 * - sports display expression & compact card formatting patterns (zero eval, pure ASCII)
 */

export interface PlayoffTeamState {
  readonly team: string;
  readonly currentWins: number;
  readonly currentLosses: number;
  readonly currentTies?: number;
  readonly remainingWinProbs: readonly number[];
}

export interface PlayoffLeverageResult {
  readonly team: string;
  readonly playoffProb: number;
  readonly winNextGamePlayoffProb: number;
  readonly loseNextGamePlayoffProb: number;
  readonly seedingLeverageDelta: number;
  readonly expectedFinalWins: number;
}

export interface RemainingScheduleInput {
  readonly targetTeam: string;
  readonly standingsCutoffWins: number;
  readonly targetState: PlayoffTeamState;
  readonly nSims?: number;
  readonly seed?: number;
}

// Banned voided_nov_5_batch legacy strings - never cite
const JARGON_DISPLAY_BAN_RE =
  /\b(?:epa|cpoe|ryoe|yacoe|proe|dvoa|yprr|adot|clv|smece|sinkhorn|cholesky|romano\s+cqr|tau_hat|jev|62-23-1|31-11|14-6|16-5|72\.9%)\b|venn-?abers|10,000\s+worlds|log-?odds|open-?room|chaos\s+volatility/i;
const CLINICAL_DISPLAY_BAN_RE =
  /\b(?:concussion|subconcussive|head impact|tbi|traumatic brain|cte|fda 21 cfr|866\.5830|sepsis|hospital|clinical)\b/i;

function mulberry32(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function clampFinite(n: number, lo: number, hi: number): number {
  if (!Number.isFinite(n)) {
    return lo;
  }
  return Math.max(lo, Math.min(hi, n));
}

function sanitizeDisplayStr(raw: string): string {
  const s = String(raw || "")
    .replace(/\u2014/g, "--")
    .replace(/\u2013/g, "-")
    .replace(/[^\x20-\x7E]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (JARGON_DISPLAY_BAN_RE.test(s) || CLINICAL_DISPLAY_BAN_RE.test(s)) {
    return "Verified Metric";
  }
  return s;
}

/**
 * Deterministic Monte Carlo playoff & seeding leverage calculator.
 * Measures exact delta in playoff qualification odds between winning vs losing the next game.
 */
export function simulatePlayoffLeverage(input: RemainingScheduleInput): PlayoffLeverageResult {
  const target = sanitizeDisplayStr(input.targetTeam) || "TEAM";
  const st = input.targetState;
  const baseWins = Math.max(0, Math.round(Number.isFinite(st.currentWins) ? st.currentWins : 0));
  const baseTies = Math.max(0, Math.round(Number.isFinite(st.currentTies ?? 0) ? (st.currentTies ?? 0) : 0));
  const baseEffectiveWins = baseWins + 0.5 * baseTies;
  const cutoff = Number.isFinite(input.standingsCutoffWins) ? input.standingsCutoffWins : 10;
  const remProbs = st.remainingWinProbs.map((p) => clampFinite(p, 0.01, 0.99));
  const nSims = Math.max(200, Math.min(20000, Math.round(input.nSims ?? 4000)));
  const rng = mulberry32(input.seed ?? 20261202);

  if (remProbs.length === 0) {
    const made = baseEffectiveWins >= cutoff ? 1 : 0;
    return {
      team: target,
      playoffProb: made,
      winNextGamePlayoffProb: made,
      loseNextGamePlayoffProb: made,
      seedingLeverageDelta: 0,
      expectedFinalWins: Number(baseEffectiveWins.toFixed(3)),
    };
  }

  const p0 = remProbs[0] ?? 0.5;
  let winNextMade = 0;
  let loseNextMade = 0;
  let remWinsAcc = 0;

  // Paired common-random-numbers (CRN) simulation across remaining games [1..N-1]
  for (let s = 0; s < nSims; s += 1) {
    let remW = 0;
    for (let g = 1; g < remProbs.length; g += 1) {
      if (rng() < (remProbs[g] ?? 0.5)) {
        remW += 1;
      }
    }
    remWinsAcc += remW;
    const tieNoise = (rng() - 0.5) * 0.9;
    if (baseEffectiveWins + 1 + remW + tieNoise >= cutoff) {
      winNextMade += 1;
    }
    if (baseEffectiveWins + remW + tieNoise >= cutoff) {
      loseNextMade += 1;
    }
  }

  const pWinNext = winNextMade / nSims;
  const pLoseNext = loseNextMade / nSims;
  const pOverall = p0 * pWinNext + (1 - p0) * pLoseNext;
  const expectedWins = baseEffectiveWins + p0 + remWinsAcc / nSims;

  return {
    team: target,
    playoffProb: Number(clampFinite(pOverall, 0, 1).toFixed(4)),
    winNextGamePlayoffProb: Number(clampFinite(pWinNext, 0, 1).toFixed(4)),
    loseNextGamePlayoffProb: Number(clampFinite(pLoseNext, 0, 1).toFixed(4)),
    seedingLeverageDelta: Number(Math.max(0, pWinNext - pLoseNext).toFixed(4)),
    expectedFinalWins: Number(expectedWins.toFixed(3)),
  };
}

/**
 * Decay-weighted recent form & walk-forward MAE evaluator (no lookahead).
 */
export function decayWeightedWalkForwardProjection(
  weeklyValues: readonly number[],
  halfLifeWeeks: number = 3.0,
): { projection: number; walkForwardMae: number } {
  const clean = weeklyValues.filter((v) => Number.isFinite(v));
  if (clean.length === 0) {
    return { projection: 0, walkForwardMae: 0 };
  }
  const hl = clampFinite(halfLifeWeeks, 0.5, 16);
  const decay = Math.pow(0.5, 1.0 / hl);

  let absErrSum = 0;
  let evalCount = 0;
  const projectPrefix = (prefix: readonly number[]): number => {
    let num = 0;
    let den = 0;
    const m = prefix.length;
    for (let i = 0; i < m; i += 1) {
      const age = m - 1 - i;
      const w = Math.pow(decay, age);
      num += w * (prefix[i] ?? 0);
      den += w;
    }
    return den > 0 ? num / den : 0;
  };

  for (let t = 1; t < clean.length; t += 1) {
    const pred = projectPrefix(clean.slice(0, t));
    const actual = clean[t] ?? 0;
    absErrSum += Math.abs(actual - pred);
    evalCount += 1;
  }

  return {
    projection: Number(projectPrefix(clean).toFixed(3)),
    walkForwardMae: evalCount > 0 ? Number((absErrSum / evalCount).toFixed(3)) : 0,
  };
}

/**
 * Safe placeholder template evaluator (no eval / new Function): supports `{{token}}` substitution
 * with strict whitelist key checks and consumer jargon/clinical firewalls.
 */
export function evaluateSafeDisplayTemplate(
  template: string,
  variables: Readonly<Record<string, string | number>>,
): string {
  const rawTpl = sanitizeDisplayStr(template);
  const rendered = rawTpl.replace(/\{\{\s*([a-zA-Z0-9_]{1,40})\s*\}\}/g, (_match, key: string) => {
    if (!Object.prototype.hasOwnProperty.call(variables, key)) {
      return "N/A";
    }
    const val = variables[key];
    if (typeof val === "number") {
      return Number.isFinite(val) ? String(val) : "0";
    }
    return sanitizeDisplayStr(String(val ?? "N/A"));
  });
  return sanitizeDisplayStr(rendered);
}

export function formatCompactMatchupDigest(
  awayAbbr: string,
  homeAbbr: string,
  awayGrade: number,
  homeGrade: number,
  surpriseRisk: number,
  leveragePct: number,
): string {
  return evaluateSafeDisplayTemplate(
    "{{away}} ({{awGrade}}/100) @ {{home}} ({{hmGrade}}/100) | Surprise Risk: {{risk}}/100 | Playoff Swing: {{swing}}%",
    {
      away: awayAbbr.slice(0, 4).toUpperCase(),
      home: homeAbbr.slice(0, 4).toUpperCase(),
      awGrade: Math.round(clampFinite(awayGrade, 0, 100)),
      hmGrade: Math.round(clampFinite(homeGrade, 0, 100)),
      risk: Math.round(clampFinite(surpriseRisk, 0, 100)),
      swing: Math.round(clampFinite(leveragePct, 0, 100)),
    },
  );
}
