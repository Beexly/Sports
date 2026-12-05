/**
 * Sealed-ledger verification math - PURE functions, no I/O.
 *
 * Every public number on /record and /calibration is recomputed from the
 * Neon ledger (picks + games + pick_settlement_events + pick_proof_receipts)
 * by scripts/verify-ledger.ts using exactly these functions. Nothing here is
 * hardcoded; the artifact the pages render is the script's output.
 *
 * Conventions (documented, matching the engine's own CLV sign rule in
 * packages/prediction-engine/src/clv-capture.ts):
 *  - Staking: flat 1 unit per settled pick. WIN profit = decimal(lock price) - 1,
 *    LOSS = -1u, PUSH = 0u, VOID excluded from the settled ledger.
 *  - CLV: POSITIVE = beat the close. Points for SPREAD/TOTAL, probability for
 *    MONEYLINE. Recomputed from the stored lock/close fields, never trusted
 *    from a precomputed aggregate.
 *  - Calibration gate: no win-rate percentage is publishable until at least
 *    CALIBRATION_TARGET (200) official plays are settled AND CLV-backed
 *    (a closing line or price is recorded for the pick).
 */

/** Official plays that must be CLV-backed and settled before any win rate ships. */
export const CALIBRATION_TARGET = 200;

/** The only pick grades that count as an official play (never PASS). */
export const OFFICIAL_GRADES = ["STRONG_PLAY", "ELITE_PLAY"] as const;
export type OfficialGrade = (typeof OFFICIAL_GRADES)[number];

export type SettledResult = "WIN" | "LOSS" | "PUSH";

export function isSettledResult(result: string | null | undefined): result is SettledResult {
  return result === "WIN" || result === "LOSS" || result === "PUSH";
}

/** American price -> decimal odds. -110 -> 1.909..., +150 -> 2.5. */
export function americanToDecimal(american: number): number | null {
  if (!Number.isFinite(american) || american === 0) return null;
  if (american > 0) return 1 + american / 100;
  return 1 + 100 / Math.abs(american);
}

/** American price -> implied probability (with vig, as quoted). */
export function americanToImpliedProb(american: number): number | null {
  const dec = americanToDecimal(american);
  return dec === null ? null : 1 / dec;
}

/**
 * Flat-stake unit profit for a settled pick.
 * WIN needs a recorded lock price (American); without one the pick cannot
 * contribute honestly to the units total and returns null (coverage gap,
 * never an invented price).
 */
export function unitProfit(result: SettledResult, lockPriceAmerican: number | null): number | null {
  if (result === "PUSH") return 0;
  if (result === "LOSS") return -1;
  const dec = lockPriceAmerican === null ? null : americanToDecimal(lockPriceAmerican);
  if (dec === null) return null;
  return dec - 1;
}

export type ClvMarket = "SPREAD" | "TOTAL" | "MONEYLINE" | "OTHER";

export interface ClvInput {
  readonly market: ClvMarket;
  /** e.g. "UNDER 43.5", "New York Giants -1.5", "Moneyline" */
  readonly selection: string;
  readonly lockLine: number | null;
  readonly closeLine: number | null;
  readonly lockPrice: number | null;
  readonly closePrice: number | null;
  /** Team names, to derive HOME/AWAY side for spread CLV (engine convention). */
  readonly homeTeamName?: string | null;
  readonly awayTeamName?: string | null;
}

export interface ClvRecomputed {
  readonly kind: "POINTS" | "PROBABILITY";
  /** Positive = beat the close. */
  readonly value: number;
}

/**
 * Recompute CLV from lock vs close, mirroring the engine's own conventions
 * (packages/prediction-engine/src/clv.ts - POSITIVE = beat the close):
 *  - TOTAL UNDER: pick - close. TOTAL OVER: close - pick.
 *  - SPREAD: lines are HOME-perspective. Side comes from the selected team:
 *    HOME -> pick - close; AWAY -> close - pick. When the side cannot be
 *    derived from the team names the row is left ungraded (null), never
 *    guessed.
 *  - MONEYLINE: implied(close) - implied(lock).
 * Returns null when the fields needed for that market are absent.
 */
export function recomputeClv(input: ClvInput): ClvRecomputed | null {
  const { market, selection, lockLine, closeLine, lockPrice, closePrice } = input;
  if (market === "TOTAL" && lockLine !== null && closeLine !== null) {
    const under = /^\s*UNDER/i.test(selection);
    const over = /^\s*OVER/i.test(selection);
    if (!under && !over) return null;
    return { kind: "POINTS", value: under ? lockLine - closeLine : closeLine - lockLine };
  }
  if (market === "SPREAD" && lockLine !== null && closeLine !== null) {
    const home = (input.homeTeamName ?? "").trim().toLowerCase();
    const away = (input.awayTeamName ?? "").trim().toLowerCase();
    const sel = selection.trim().toLowerCase();
    const isHome = home.length > 0 && sel.startsWith(home);
    const isAway = away.length > 0 && sel.startsWith(away);
    if (isHome === isAway) return null; // ambiguous or unknown side: do not guess
    return {
      kind: "POINTS",
      value: isHome ? lockLine - closeLine : closeLine - lockLine,
    };
  }
  if (lockPrice !== null && closePrice !== null) {
    const lockProb = americanToImpliedProb(lockPrice);
    const closeProb = americanToImpliedProb(closePrice);
    if (lockProb === null || closeProb === null) return null;
    return { kind: "PROBABILITY", value: closeProb - lockProb };
  }
  return null;
}

/** A pick is CLV-backed when a closing line OR closing price is recorded. */
export function isClvBacked(closeLine: number | null, closePrice: number | null): boolean {
  return closeLine !== null || closePrice !== null;
}

export interface OfficialPickRow {
  readonly result: string;
  readonly isPublished: boolean;
  readonly tier: string;
  readonly pickGrade: string;
  readonly clvCloseLine: number | null;
  readonly clvClosePrice: number | null;
}

export function isOfficialPlay(row: OfficialPickRow): boolean {
  return (
    row.isPublished &&
    row.tier === "PREMIUM" &&
    (OFFICIAL_GRADES as readonly string[]).includes(row.pickGrade)
  );
}

export interface CalibrationGate {
  /** Official plays settled AND CLV-backed. */
  readonly clvBackedSettled: number;
  readonly target: number;
  readonly unlocked: boolean;
  /** Null until unlocked. Wins / (wins + losses); pushes excluded. */
  readonly winRate: number | null;
}

/**
 * The 200-bet law. Win rate stays null (and therefore unrenderable) until
 * enough CLV-backed official settled bets exist. Counts always render.
 */
export function calibrationGate(rows: readonly OfficialPickRow[]): CalibrationGate {
  let wins = 0;
  let losses = 0;
  let clvBackedSettled = 0;
  for (const row of rows) {
    if (!isOfficialPlay(row) || !isSettledResult(row.result)) continue;
    if (!isClvBacked(row.clvCloseLine, row.clvClosePrice)) continue;
    clvBackedSettled += 1;
    if (row.result === "WIN") wins += 1;
    else if (row.result === "LOSS") losses += 1;
  }
  const unlocked = clvBackedSettled >= CALIBRATION_TARGET;
  const decided = wins + losses;
  return {
    clvBackedSettled,
    target: CALIBRATION_TARGET,
    unlocked,
    winRate: unlocked && decided > 0 ? wins / decided : null,
  };
}

export interface WlpCounts {
  readonly wins: number;
  readonly losses: number;
  readonly pushes: number;
  readonly settled: number;
}

export function countWlp(results: readonly string[]): WlpCounts {
  let wins = 0;
  let losses = 0;
  let pushes = 0;
  for (const r of results) {
    if (r === "WIN") wins += 1;
    else if (r === "LOSS") losses += 1;
    else if (r === "PUSH") pushes += 1;
  }
  return { wins, losses, pushes, settled: wins + losses + pushes };
}

/** Round to 2 decimals without float drift in the artifact. */
export function round2(n: number): number {
  return Math.round(n * 100) / 100;
}

/** Round to 4 decimals (CLV probability values). */
export function round4(n: number): number {
  return Math.round(n * 10000) / 10000;
}

export interface ConfidenceBucket {
  readonly label: string;
  readonly min: number;
  readonly max: number;
  readonly count: number;
}

/**
 * Confidence-band distribution of settled official plays. Counts only:
 * per-band observed rates are win-rate percentages and stay locked behind
 * the same 200-bet gate.
 */
export function confidenceBuckets(confidences: readonly number[]): ConfidenceBucket[] {
  const bands = [
    { label: "50-59", min: 50, max: 59 },
    { label: "60-69", min: 60, max: 69 },
    { label: "70-79", min: 70, max: 79 },
    { label: "80-89", min: 80, max: 89 },
    { label: "90-100", min: 90, max: 100 },
  ];
  return bands.map((b) => ({
    ...b,
    count: confidences.filter((c) => Number.isFinite(c) && c >= b.min && c <= b.max).length,
  }));
}

export type ConfidenceTierBandLabel = "50-59" | "60-69" | "70-79" | "80-89" | "90-100";

export interface ConfidenceTierPickInput extends OfficialPickRow {
  readonly confidence: number | null;
  readonly clvLockPrice?: number | null;
  readonly entryOdds?: number | null;
  readonly pickType?: string | null;
}

export interface ConfidenceTierRecord {
  readonly label: ConfidenceTierBandLabel;
  readonly min: number;
  readonly max: number;
  readonly count: number;
  readonly wins: number;
  readonly losses: number;
  readonly pushes: number;
  readonly decided: number;
  readonly units: number;
  readonly pricedPicks: number;
  /** Strictly null whenever !gateUnlocked || decided < 15. */
  readonly observedWinRate: number | null;
}

const TIER_BANDS: ReadonlyArray<{
  readonly label: ConfidenceTierBandLabel;
  readonly min: number;
  readonly max: number;
}> = [
  { label: "50-59", min: 50, max: 59 },
  { label: "60-69", min: 60, max: 69 },
  { label: "70-79", min: 70, max: 79 },
  { label: "80-89", min: 80, max: 89 },
  { label: "90-100", min: 90, max: 100 },
];

function bandIndexForConfidence(confidence: number | null): number {
  if (confidence === null || !Number.isFinite(confidence)) return -1;
  if (confidence < 50 || confidence > 100) return -1;
  if (confidence < 60) return 0;
  if (confidence < 70) return 1;
  if (confidence < 80) return 2;
  if (confidence < 90) return 3;
  return 4;
}

/**
 * Per-tier W-L-P, net units, and gated observed win rate across official
 * settled plays. Honors the 200-bet law AND per-tier minimum sample floor:
 * `observedWinRate` is strictly `null` unless `gateUnlocked && decided >= 15`.
 */
export function confidenceTierBreakdown(
  rows: readonly ConfidenceTierPickInput[],
  gateUnlocked: boolean,
): ConfidenceTierRecord[] {
  const accumulators = TIER_BANDS.map(() => ({
    wins: 0,
    losses: 0,
    pushes: 0,
    units: 0,
    pricedPicks: 0,
  }));

  for (const row of rows) {
    if (!isOfficialPlay(row) || !isSettledResult(row.result)) continue;
    const bandIdx = bandIndexForConfidence(row.confidence);
    if (bandIdx < 0) continue;
    const acc = accumulators[bandIdx]!;
    if (row.result === "WIN") acc.wins += 1;
    else if (row.result === "LOSS") acc.losses += 1;
    else if (row.result === "PUSH") acc.pushes += 1;

    const profit = unitProfit(row.result, row.clvLockPrice ?? row.entryOdds ?? null);
    if (profit !== null) {
      acc.units += profit;
      acc.pricedPicks += 1;
    }
  }

  return TIER_BANDS.map((band, idx) => {
    const acc = accumulators[idx]!;
    const count = acc.wins + acc.losses + acc.pushes;
    const decided = acc.wins + acc.losses;
    return {
      label: band.label,
      min: band.min,
      max: band.max,
      count,
      wins: acc.wins,
      losses: acc.losses,
      pushes: acc.pushes,
      decided,
      units: round2(acc.units),
      pricedPicks: acc.pricedPicks,
      observedWinRate: gateUnlocked && decided >= 15 ? round4(acc.wins / decided) : null,
    };
  });
}

export interface ConfidenceTierAuditMarketRow {
  readonly key: "SPREAD" | "TOTAL" | "MONEYLINE" | "PLAYER_PROP";
  readonly label: "Spreads" | "Totals" | "Moneylines" | "Player Props";
  readonly settledCount: number;
  readonly maxCertifiedTierInt: number;
  readonly certified80Plus: boolean;
  readonly inversionsDetected: boolean;
  readonly statusSummary: string;
}

export interface ConfidenceTierAuditSummary {
  readonly available: boolean;
  readonly schemaVersion: string | null;
  readonly minBucketSample: number;
  readonly totalAuditedPlays: number;
  readonly overallMaxTierCapInt: number;
  readonly highTierCappedBelow80: boolean;
  readonly headlineStatus: string;
  readonly plainEnglishExplanation: string;
  readonly markets: readonly ConfidenceTierAuditMarketRow[];
  readonly artifactSha256Prefix: string | null;
}

const JARGON_PATTERNS: ReadonlyArray<readonly [RegExp, string]> = [
  [/\b(?:Brier|ECE|PAVA|isotonic|Wilson|Poisson-binomial|Sniper\s*5|JEV|Sinkhorn|Cholesky|HMNN|DropConnect|Romano\s*CQR|tau_hat|Optimal\s*Transport)\b/gi, "score audit"],
  [/10,000\s*worlds/gi, "game simulations"],
  [/\block\b/gi, "cap"],
];

/** Scrub internal modeling jargon or prohibited hype words from public summary strings. */
export function sanitizeTierAuditCopy(text: string): string {
  let clean = text;
  for (const [pattern, replacement] of JARGON_PATTERNS) {
    clean = clean.replace(pattern, replacement);
  }
  return clean.replace(/\s+/g, " ").trim();
}

const MARKET_DISPLAY_META: ReadonlyArray<{
  readonly key: "SPREAD" | "TOTAL" | "MONEYLINE" | "PLAYER_PROP";
  readonly label: "Spreads" | "Totals" | "Moneylines" | "Player Props";
}> = [
  { key: "SPREAD", label: "Spreads" },
  { key: "TOTAL", label: "Totals" },
  { key: "MONEYLINE", label: "Moneylines" },
  { key: "PLAYER_PROP", label: "Player Props" },
];

const DEFAULT_FALLBACK_SUMMARY: ConfidenceTierAuditSummary = {
  available: false,
  schemaVersion: null,
  minBucketSample: 30,
  totalAuditedPlays: 0,
  overallMaxTierCapInt: 79,
  highTierCappedBelow80: true,
  headlineStatus: "Market cap active until full-sample tier proof",
  plainEnglishExplanation:
    "Spreads, Totals, and Moneylines are tracked in separate buckets, and no high score badge (80/100+) is issued unless that exact market bucket proves it over a full sample.",
  markets: MARKET_DISPLAY_META.map((m) => ({
    key: m.key,
    label: m.label,
    settledCount: 0,
    maxCertifiedTierInt: 79,
    certified80Plus: false,
    inversionsDetected: false,
    statusSummary: "Collecting market sample; capped below 80/100",
  })),
  artifactSha256Prefix: null,
};

function asRecord(value: unknown): Record<string, unknown> | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

/**
 * Build a plain-English, jargon-free summary from a parsed
 * `confidence_tier_lock_2026.json` payload. Returns an honest fallback when
 * missing or malformed.
 */
export function summarizeConfidenceTierCalibrationArtifact(
  raw: unknown,
): ConfidenceTierAuditSummary {
  const doc = asRecord(raw);
  if (!doc) return DEFAULT_FALLBACK_SUMMARY;

  const marketsObj = asRecord(doc.markets);
  const configObj = asRecord(doc.config);
  const popObj = asRecord(doc.population);
  if (!marketsObj) return DEFAULT_FALLBACK_SUMMARY;

  const minBucketSample =
    typeof configObj?.min_bucket_n === "number" && Number.isFinite(configObj.min_bucket_n)
      ? Math.max(1, Math.round(configObj.min_bucket_n))
      : 30;
  const totalAuditedPlays =
    typeof popObj?.decided === "number" && Number.isFinite(popObj.decided)
      ? Math.max(0, Math.round(popObj.decided))
      : 0;

  const markets: ConfidenceTierAuditMarketRow[] = MARKET_DISPLAY_META.map((meta) => {
    const entry = asRecord(marketsObj[meta.key]);
    const settledCount =
      typeof entry?.settled === "number" && Number.isFinite(entry.settled)
        ? Math.max(0, Math.round(entry.settled))
        : 0;
    const rawCap =
      typeof entry?.max_certified_tier_int === "number" &&
      Number.isFinite(entry.max_certified_tier_int)
        ? Math.round(entry.max_certified_tier_int)
        : 79;
    const maxCertifiedTierInt = Math.max(50, Math.min(99, rawCap));
    const certified80Plus = entry?.certified_80_plus_any === true && maxCertifiedTierInt >= 80;
    const inversionsDetected = entry?.inversions_detected === true;

    const statusSummary =
      settledCount === 0
        ? `No settled audit sample yet · Capped below 80/100`
        : certified80Plus
          ? `Full sample cleared · High tiers open up to ${maxCertifiedTierInt}/100`
          : `Max tier ${maxCertifiedTierInt}/100 across ${settledCount.toLocaleString("en-US")} plays · 80/100+ held back`;

    return {
      key: meta.key,
      label: meta.label,
      settledCount,
      maxCertifiedTierInt,
      certified80Plus,
      inversionsDetected,
      statusSummary: sanitizeTierAuditCopy(statusSummary),
    };
  });

  const activeMarkets = markets.filter((m) => m.settledCount > 0);
  const overallMaxTierCapInt =
    activeMarkets.length > 0
      ? Math.max(...activeMarkets.map((m) => m.maxCertifiedTierInt))
      : 79;
  const highTierCappedBelow80 =
    activeMarkets.length === 0 || !activeMarkets.every((m) => m.certified80Plus);

  const rawHeadline = highTierCappedBelow80
    ? `Market cap active · Highest open tier ${overallMaxTierCapInt}/100`
    : `Market-verified ceiling ${overallMaxTierCapInt}/100`;

  const rawExplanation =
    "Spreads, Totals, and Moneylines are tracked in separate buckets, and no high score badge (80/100+) is issued unless that exact market bucket proves it over a full sample.";

  const shaRaw = typeof doc.artifact_sha256 === "string" ? doc.artifact_sha256 : null;

  return {
    available: true,
    schemaVersion: typeof doc.schema === "string" ? doc.schema : null,
    minBucketSample,
    totalAuditedPlays,
    overallMaxTierCapInt,
    highTierCappedBelow80,
    headlineStatus: sanitizeTierAuditCopy(rawHeadline),
    plainEnglishExplanation: sanitizeTierAuditCopy(rawExplanation),
    markets,
    artifactSha256Prefix: shaRaw && /^[0-9a-f]{12,}$/i.test(shaRaw) ? shaRaw.slice(0, 12) : null,
  };
}