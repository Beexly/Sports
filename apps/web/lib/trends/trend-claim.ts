// apps/web/lib/trends/trend-claim.ts
// Falsifiable trend claims with Laplace + Wilson honesty
// Every claim MUST carry: n, k, laplace_p, wilson_ci_lo, wilson_ci_hi, honest: true

export interface TrendClaim {
  /** Human-readable claim */
  claim: string;
  /** Sport/league context */
  domain: 'NFL' | 'NCAAF' | 'NBA' | 'CBB' | 'MLB' | 'NHL';
  /** Sample size (total observations) */
  n: number;
  /** Successes (e.g., overs hit, covers made) */
  k: number;
  /** Observed rate k/n */
  observedRate: number;
  /** Laplace-smoothed probability (k+1)/(n+2) */
  laplaceP: number;
  /** Wilson 95% CI lower bound */
  wilsonCiLo: number;
  /** Wilson 95% CI upper bound */
  wilsonCiHi: number;
  /** Minimum sample floor for this claim type */
  minN: number;
  /** Whether claim meets honesty bar (n >= minN AND wilsonCiLo > 0.5 for positive claims) */
  honest: boolean;
  /** ISO timestamp of claim generation */
  generatedAt: string;
  /** Source data lineage */
  lineage: {
    dataset: string;
    queryHash: string;
    foldedBy: string; // 'game' | 'player' | 'team' | 'week'
  };
}

export interface TrendClaimOptions {
  claim: string;
  domain: TrendClaim['domain'];
  n: number;
  k: number;
  minN?: number;
  lineage: TrendClaim['lineage'];
}

/** Wilson score interval (95%) */
export function wilsonCI(k: number, n: number, z = 1.96): { lo: number; hi: number } {
  if (n === 0) return { lo: 0, hi: 1 };
  const p = k / n;
  const denom = 1 + z * z / n;
  const centre = (p + z * z / (2 * n)) / denom;
  const half = (z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom;
  return { lo: Math.max(0, centre - half), hi: Math.min(1, centre + half) };
}

/** Create a trend claim with full honesty metadata */
export function createTrendClaim(opts: TrendClaimOptions): TrendClaim {
  const { n, k, minN = 30, lineage, ...rest } = opts;
  const observedRate = n > 0 ? k / n : 0;
  const laplaceP = (k + 1) / (n + 2);
  const { lo: wilsonCiLo, hi: wilsonCiHi } = wilsonCI(k, n);
  const honest = n >= minN && wilsonCiLo > 0.5; // positive claim bar

  return {
    ...rest,
    n,
    k,
    observedRate,
    laplaceP,
    wilsonCiLo,
    wilsonCiHi,
    minN,
    honest,
    generatedAt: new Date().toISOString(),
    lineage,
  };
}

/** Default minimum sample floors by claim type */
export const MIN_N_FLOORS = {
  'team_trend': 30,
  'player_prop': 50,
  'situational': 100,
  'market_efficiency': 200,
} as const;

/** Validate a trend claim meets org standards */
export function validateTrendClaim(claim: TrendClaim): { valid: boolean; errors: string[] } {
  const errors: string[] = [];
  if (claim.n < claim.minN) errors.push(`Sample n=${claim.n} below floor ${claim.minN}`);
  if (claim.honest && claim.wilsonCiLo <= 0.5) errors.push('Wilson CI lower bound <= 0.5 for positive claim');
  if (claim.laplaceP < 0 || claim.laplaceP > 1) errors.push('Laplace P out of bounds');
  return { valid: errors.length === 0, errors };
}

/** Format claim for logging/audit */
export function formatTrendClaim(claim: TrendClaim): string {
  const badge = claim.honest ? '✅ HONEST' : '❌ REJECTED';
  return `${badge} | ${claim.claim} | n=${claim.n} k=${claim.k} p̂=${claim.observedRate.toFixed(3)} Laplace=${claim.laplaceP.toFixed(3)} Wilson=[${claim.wilsonCiLo.toFixed(3)},${claim.wilsonCiHi.toFixed(3)}] | ${claim.lineage.dataset}`;
}