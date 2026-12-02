import { bk579InductiveAndCrossVennAbersCalibrate } from "./sovereign-v66-venn-abers-beta-fwl-snaptiming.js";

const PROB_EPS = 1e-6;

const BANNED_BOOKMAKER_TOKENS = [
  "bookmaker",
  "implied_prob",
  "market_prob",
  "close_prob",
  "open_line",
  "closing_line",
  "moneyline",
  "spread_line",
  "total_line",
  "vegas",
  "pinnacle",
  "draftkings",
  "fanduel",
  "betmgm",
  "caesars",
  "hold_pct",
  "devig",
] as const;

export interface Shadow4ComponentProbs {
  readonly pGbdt: number;
  readonly pCatboost: number;
  readonly pTabicl: number;
  readonly pNeural: number;
}

export interface Shadow4FusionResult {
  readonly pShadow4: number;
  readonly meanLogit: number;
  readonly bookmakerFeaturesCount: 0;
}

export interface VennAbersEpistemicPoint {
  readonly p0: number;
  readonly p1: number;
  readonly pCalibrated: number;
  readonly epistemicWidth: number;
  readonly probSe: number;
}

export interface BakerMcHaleEpistemicKellyResult {
  readonly prob: number;
  readonly decimalOdds: number;
  readonly marketImplied: number;
  readonly edge: number;
  readonly probSe: number;
  readonly rawKelly: number;
  readonly shrunkenKelly: number;
  readonly shrinkageRatio: number;
  readonly maxStakeUsd: number | null;
  readonly passRecommended: boolean;
}

export interface OpenMeteoPhysicsSnapshot {
  readonly isDome: boolean;
  readonly windMphP50?: number;
  readonly windMphP90?: number;
  readonly gustMphP90?: number;
  readonly precipPctP50?: number;
  readonly tempFP10?: number;
}

export interface WeatherPhysicsDeltaResult {
  readonly passEpaDelta: number;
  readonly expectedTotalPointsDelta: number;
  readonly fgMakeProbDeltaOver45Yd: number;
  readonly rushProeShift: number;
  readonly weatherUncertaintyBandMph: number;
  readonly bookmakerFeaturesCount: 0;
}

function clipProb(p: number): number {
  if (!Number.isFinite(p) || p <= 0 || p >= 1) {
    throw new RangeError(`Probability must be finite and strictly in (0, 1), got ${p}`);
  }
  return Math.min(1 - PROB_EPS, Math.max(PROB_EPS, p));
}

export function logit(p: number): number {
  const pc = clipProb(p);
  return Math.log(pc / (1 - pc));
}

export function sigmoid(z: number): number {
  if (!Number.isFinite(z)) {
    throw new RangeError(`Logit must be finite, got ${z}`);
  }
  const zc = Math.min(30, Math.max(-30, z));
  return 1 / (1 + Math.exp(-zc));
}

export function assertZeroBookmakerFeatureNames(featureNames: readonly string[]): void {
  const bad = featureNames.filter((name) => {
    const low = name.toLowerCase();
    return BANNED_BOOKMAKER_TOKENS.some((tok) => low.includes(tok));
  });
  if (bad.length > 0) {
    throw new Error(`Zero-bookmaker invariant violated pre-Stage-5: ${bad.join(", ")}`);
  }
}

export function shadow4LogitEqualFusion(
  probs: Shadow4ComponentProbs,
  featureNames: readonly string[] = [],
): Shadow4FusionResult {
  assertZeroBookmakerFeatureNames(featureNames);
  const components = [probs.pGbdt, probs.pCatboost, probs.pTabicl, probs.pNeural];
  let sumLogit = 0;
  for (const p of components) {
    sumLogit += logit(p);
  }
  const meanLogit = sumLogit * 0.25;
  return {
    pShadow4: Number(sigmoid(meanLogit).toFixed(6)),
    meanLogit: Number(meanLogit.toFixed(6)),
    bookmakerFeaturesCount: 0,
  };
}

export function vennAbersEpistemicShadow4(
  calScores: readonly number[],
  calLabels: readonly number[],
  queryScores: readonly number[],
  foldIds?: readonly number[],
): readonly VennAbersEpistemicPoint[] {
  const va = bk579InductiveAndCrossVennAbersCalibrate(calScores, calLabels, queryScores, foldIds);
  return va.pCalibrated.map((pCal, i) => {
    const p0 = va.p0Lower[i] ?? pCal;
    const p1 = va.p1Upper[i] ?? pCal;
    const width = Math.max(0, p1 - p0);
    return {
      p0: Number(p0.toFixed(6)),
      p1: Number(p1.toFixed(6)),
      pCalibrated: Number(pCal.toFixed(6)),
      epistemicWidth: Number(width.toFixed(6)),
      probSe: Number((0.5 * width).toFixed(6)),
    };
  });
}

export function bakerMcHaleShrunkKellyFromEpistemic(
  prob: number,
  decimalOdds: number,
  probSe: number,
  options: { readonly maxFraction?: number; readonly bankrollUsd?: number; readonly limitUsd?: number } = {},
): BakerMcHaleEpistemicKellyResult {
  const p = clipProb(prob);
  if (!Number.isFinite(decimalOdds) || decimalOdds <= 1.0) {
    throw new RangeError(`decimalOdds must be > 1.0, got ${decimalOdds}`);
  }
  if (!Number.isFinite(probSe) || probSe < 0) {
    throw new RangeError(`probSe must be finite and >= 0, got ${probSe}`);
  }
  const maxFraction = options.maxFraction ?? 0.05;
  const b = decimalOdds - 1.0;
  const rawKelly = Math.min(maxFraction, Math.max(0, (p * decimalOdds - 1.0) / b));
  const marketImplied = 1.0 / decimalOdds;
  const edge = p - marketImplied;
  const shrink =
    edge > 0 && probSe > 0 ? (edge * edge) / (edge * edge + probSe * probSe) : edge > 0 ? 1.0 : 0.0;
  const shrunkenKelly = rawKelly > 0 ? Math.min(maxFraction, rawKelly * shrink) : 0.0;
  let maxStakeUsd: number | null = null;
  if (options.bankrollUsd !== undefined && options.limitUsd !== undefined) {
    maxStakeUsd = Math.min(options.bankrollUsd * shrunkenKelly, options.limitUsd);
  } else if (options.bankrollUsd !== undefined) {
    maxStakeUsd = options.bankrollUsd * shrunkenKelly;
  } else if (options.limitUsd !== undefined) {
    maxStakeUsd = options.limitUsd;
  }
  const passRecommended = shrunkenKelly <= 1e-4 || edge <= probSe;
  return {
    prob: Number(p.toFixed(6)),
    decimalOdds: Number(decimalOdds.toFixed(4)),
    marketImplied: Number(marketImplied.toFixed(6)),
    edge: Number(edge.toFixed(6)),
    probSe: Number(probSe.toFixed(6)),
    rawKelly: Number(rawKelly.toFixed(6)),
    shrunkenKelly: Number(shrunkenKelly.toFixed(6)),
    shrinkageRatio: rawKelly > 0 ? Number((shrunkenKelly / rawKelly).toFixed(6)) : 0,
    maxStakeUsd: maxStakeUsd !== null ? Number(maxStakeUsd.toFixed(2)) : null,
    passRecommended,
  };
}

export function computeOpenMeteoEnvironmentalPhysics(
  weather: OpenMeteoPhysicsSnapshot,
): WeatherPhysicsDeltaResult {
  if (weather.isDome) {
    return {
      passEpaDelta: 0,
      expectedTotalPointsDelta: 0,
      fgMakeProbDeltaOver45Yd: 0,
      rushProeShift: 0,
      weatherUncertaintyBandMph: 0,
      bookmakerFeaturesCount: 0,
    };
  }
  const windP50 = Math.max(0, weather.windMphP50 ?? 0);
  const windP90 = Math.max(windP50, weather.windMphP90 ?? windP50);
  const gustP90 = Math.max(windP50, weather.gustMphP90 ?? windP90);
  const precipP50 = Math.max(0, Math.min(100, weather.precipPctP50 ?? 0));
  const tempFP10 = weather.tempFP10 ?? 60;

  const sustainedExcess = Math.max(0, windP50 - 12.0);
  const gustExcess = Math.max(0, gustP90 - 20.0);
  const precipFactor = precipP50 >= 40 ? (precipP50 - 30) / 70.0 : 0.0;
  const freezingExcess = tempFP10 < 32.0 ? (32.0 - tempFP10) / 32.0 : 0.0;

  const passEpaDelta = -Math.min(
    0.18,
    0.0065 * sustainedExcess + 0.0022 * gustExcess + 0.032 * precipFactor + 0.024 * freezingExcess,
  );
  const expectedTotalPointsDelta = -Math.min(
    6.5,
    0.26 * sustainedExcess + 0.09 * gustExcess + 1.35 * precipFactor + 0.85 * freezingExcess,
  );
  const fgMakeProbDeltaOver45Yd = -Math.min(
    0.22,
    0.008 * Math.max(0, windP50 - 10.0) + 0.004 * Math.max(0, windP90 - 15.0) + 0.03 * precipFactor,
  );
  const rushProeShift = -Math.min(0.12, 0.0045 * sustainedExcess + 0.0015 * gustExcess + 0.025 * precipFactor);
  const windMinP10 = Math.max(0, windP50 * 0.7);
  return {
    passEpaDelta: Number(passEpaDelta.toFixed(6)),
    expectedTotalPointsDelta: Number(expectedTotalPointsDelta.toFixed(4)),
    fgMakeProbDeltaOver45Yd: Number(fgMakeProbDeltaOver45Yd.toFixed(6)),
    rushProeShift: Number(rushProeShift.toFixed(6)),
    weatherUncertaintyBandMph: Number(Math.max(0, windP90 - windMinP10).toFixed(3)),
    bookmakerFeaturesCount: 0,
  };
}
