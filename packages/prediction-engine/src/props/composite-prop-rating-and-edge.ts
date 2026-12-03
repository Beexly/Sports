/**
 * Pure TypeScript parity engine for composite prop rating, de-vigged edge,
 * +/-0.20 market-probability clamping, quarter-Kelly sizing, alternate-line
 * logarithmic scaling, and consensus book outlier detection.
 */

export type PropSide = "over" | "under";

export interface CompositePropRatingInput {
  readonly gameTotal: number;
  readonly matchupRank: number;
  readonly l5HitPct: number;
  readonly seasonHitPct: number;
  readonly seasonAvg: number;
  readonly l5Avg: number;
  readonly line: number;
  readonly side?: PropSide;
  readonly nTeams?: number;
}

export interface PropRatingCriterion {
  readonly key: string;
  readonly label: string;
  readonly value: number;
  readonly weight: number;
  readonly contribution: number;
  readonly runningTotal: number;
  readonly widthPct: number;
  readonly detail: string;
}

export interface CompositePropRatingResult {
  readonly compositeRating: number;
  readonly side: PropSide;
  readonly criteriaWaterfall: readonly PropRatingCriterion[];
}

const GT_KNOTS: readonly (readonly [number, number])[] = [
  [39.5, 0.0],
  [41.0, 8.0],
  [43.0, 25.3333],
  [43.5, 29.3333],
  [44.5, 37.3333],
  [46.0, 50.0],
  [51.5, 96.0],
  [54.5, 100.0],
];

const ALT_LINE_PARAMS: Readonly<Record<string, readonly [number, number]>> = {
  pass_yds: [0.0045, 80.0],
  passing_yards: [0.0045, 80.0],
  rec_yds: [0.011, 40.0],
  receiving_yards: [0.011, 40.0],
  rush_yds: [0.0105, 40.0],
  rushing_yards: [0.0105, 40.0],
  receptions: [0.045, 3.5],
  pass_tds: [0.095, 1.5],
  sacks: [0.14, 1.0],
  kicking_pts: [0.032, 5.0],
  fg_made: [0.09, 1.5],
  pts: [0.035, 4.0],
  reb: [0.055, 3.0],
  ast: [0.055, 3.0],
  stl: [0.06, 1.5],
  blk: [0.06, 2.0],
};

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

function roundTo(v: number, digits: number): number {
  const m = 10 ** digits;
  return Math.round(v * m) / m;
}

export function americanToImpliedProb(americanOdds: number): number {
  if (!Number.isFinite(americanOdds) || americanOdds === 0) {
    throw new Error(`Invalid American odds: ${americanOdds}`);
  }
  return americanOdds > 0
    ? 100 / (americanOdds + 100)
    : Math.abs(americanOdds) / (Math.abs(americanOdds) + 100);
}

export function gameEnvironmentScore(gameTotal: number, side: PropSide = "over"): number {
  const first = GT_KNOTS[0]!;
  const last = GT_KNOTS[GT_KNOTS.length - 1]!;
  let overVal = 50;
  if (gameTotal <= first[0]) {
    overVal = 0;
  } else if (gameTotal >= last[0]) {
    overVal = 100;
  } else {
    for (let i = 0; i < GT_KNOTS.length - 1; i += 1) {
      const k0 = GT_KNOTS[i]!;
      const k1 = GT_KNOTS[i + 1]!;
      if (gameTotal >= k0[0] && gameTotal <= k1[0]) {
        const frac = (gameTotal - k0[0]) / Math.max(1e-9, k1[0] - k0[0]);
        overVal = k0[1] + frac * (k1[1] - k0[1]);
        break;
      }
    }
  }
  const res = side === "under" ? 100 - overVal : overVal;
  return roundTo(clamp(res, 0, 100), 4);
}

export function defensiveMatchupScore(
  rank: number,
  side: PropSide = "over",
  nTeams = 32,
): number {
  const n = Math.max(1, Math.trunc(nTeams));
  const r = clamp(rank, 1, n);
  const raw = side === "under" ? (r / n) * 100 : ((n - r) / n) * 100;
  return roundTo(clamp(raw, 0, 100), 4);
}

export function computeCompositePropRating(
  input: CompositePropRatingInput,
): CompositePropRatingResult {
  const side: PropSide = input.side ?? "over";
  const nTeams = input.nTeams ?? 32;
  const gt = gameEnvironmentScore(input.gameTotal, side);
  const mu = defensiveMatchupScore(input.matchupRank, side, nTeams);
  const l5Hr = clamp(input.l5HitPct, 0, 100);
  const seasonHr = clamp(input.seasonHitPct, 0, 100);
  const sa =
    side === "over"
      ? input.seasonAvg >= input.line
        ? 100
        : 0
      : input.seasonAvg <= input.line
        ? 100
        : 0;
  const l5a =
    side === "over"
      ? input.l5Avg >= input.line
        ? 100
        : 0
      : input.l5Avg <= input.line
        ? 100
        : 0;

  const specs: readonly [string, string, number, number, string][] = [
    ["gameTotal", "Game Environment", gt, 0.15, `Total ${input.gameTotal.toFixed(1)}`],
    [
      "matchup",
      "Defensive Matchup",
      mu,
      0.2,
      `Rank ${Math.round(input.matchupRank)}/${nTeams}`,
    ],
    ["l5HitRate", "L5 Hit Rate", l5Hr, 0.2, `${l5Hr.toFixed(1)}/100`],
    ["seasonHitRate", "Season Hit Rate", seasonHr, 0.15, `${seasonHr.toFixed(1)}/100`],
    [
      "seasonAvg",
      "Season Avg vs Line",
      sa,
      0.1,
      `${input.seasonAvg.toFixed(1)} vs ${input.line.toFixed(1)}`,
    ],
    [
      "l5Avg",
      "L5 Avg vs Line",
      l5a,
      0.2,
      `${input.l5Avg.toFixed(1)} vs ${input.line.toFixed(1)}`,
    ],
  ];

  const criteriaWaterfall: PropRatingCriterion[] = [];
  let running = 0;
  for (const [key, label, value, weight, detail] of specs) {
    const contribution = roundTo(value * weight, 4);
    running = roundTo(running + contribution, 4);
    criteriaWaterfall.push({
      key,
      label,
      value: roundTo(value, 4),
      weight,
      contribution,
      runningTotal: running,
      widthPct: roundTo(value, 2),
      detail,
    });
  }

  return {
    compositeRating: roundTo(clamp(running, 0, 100), 2),
    side,
    criteriaWaterfall,
  };
}

export function powerDevig(
  overOdds: number,
  underOdds: number,
  k = 1.053,
): readonly [number, number] {
  const po = americanToImpliedProb(overOdds) ** k;
  const pu = americanToImpliedProb(underOdds) ** k;
  const denom = Math.max(1e-12, po + pu);
  return [roundTo(po / denom, 6), roundTo(pu / denom, 6)];
}

export function clampProbabilityToMarket(
  modelProb: number,
  marketDevigProb: number,
  maxDev = 0.2,
): number {
  const pm = clamp(modelProb, 0.01, 0.99);
  const pb = clamp(marketDevigProb, 0.01, 0.99);
  return roundTo(clamp(pm, Math.max(0.01, pb - maxDev), Math.min(0.99, pb + maxDev)), 6);
}

export function quarterKellyUnits(
  prob: number,
  americanOdds: number,
  fraction = 0.25,
  maxUnits = 1.5,
): number {
  const p = clamp(prob, 0.01, 0.99);
  const b = americanOdds > 0 ? americanOdds / 100 : 100 / Math.abs(americanOdds);
  const fullKelly = (b * p - (1 - p)) / Math.max(1e-9, b);
  if (fullKelly <= 0) return 0;
  return roundTo(clamp(fullKelly * fraction * 10, 0, maxUnits), 3);
}

export function alternateLineLogAdjustment(
  baseProb: number,
  baseLine: number,
  altLine: number,
  statType: string,
  side: PropSide = "over",
): number {
  const params = ALT_LINE_PARAMS[statType.toLowerCase()] ?? [0.03, 5.0];
  const diff = altLine - baseLine;
  if (Math.abs(diff) < 1e-9) return roundTo(clamp(baseProb, 0.01, 0.99), 6);
  const mag = params[0] * Math.log2(1 + Math.min(Math.abs(diff), params[1]));
  let signed = diff > 0 ? -mag : mag;
  if (side === "under") signed = -signed;
  return roundTo(clamp(baseProb + signed, 0.01, 0.99), 6);
}

export interface BookLineQuote {
  readonly book: string;
  readonly line: number;
}

export interface ConsensusOutlierReport {
  readonly booksCount: number;
  readonly consensusMean: number | null;
  readonly consensusMedian: number | null;
  readonly outliers: readonly {
    readonly book: string;
    readonly line: number;
    readonly deviationFromMedian: number;
    readonly signal: "EASIER_OVER" | "EASIER_UNDER";
  }[];
}

export function detectConsensusLineOutliers(
  quotes: readonly BookLineQuote[],
  threshold = 1.0,
): ConsensusOutlierReport {
  if (quotes.length === 0) {
    return { booksCount: 0, consensusMean: null, consensusMedian: null, outliers: [] };
  }
  const sorted = [...quotes].map((q) => q.line).sort((a, b) => a - b);
  const n = sorted.length;
  const mid = Math.floor(n / 2);
  const median =
    n % 2 === 1 ? sorted[mid]! : 0.5 * (sorted[mid - 1]! + sorted[mid]!);
  const mean = sorted.reduce((acc, x) => acc + x, 0) / n;
  const outliers = quotes
    .map((q) => {
      const dev = roundTo(q.line - median, 3);
      return {
        book: q.book,
        line: q.line,
        deviationFromMedian: dev,
        signal: (dev < 0 ? "EASIER_OVER" : "EASIER_UNDER") as
          | "EASIER_OVER"
          | "EASIER_UNDER",
      };
    })
    .filter((o) => Math.abs(o.deviationFromMedian) >= threshold);

  return {
    booksCount: n,
    consensusMean: roundTo(mean, 3),
    consensusMedian: roundTo(median, 3),
    outliers,
  };
}
