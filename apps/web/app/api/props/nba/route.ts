import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { db, isStubMode } from "@sports/db";
import { jsonNoStore } from "@/lib/api/no-store";
import {
  extractForceParam,
  isNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { upsertSortedLeaderboard } from "@/lib/cache/sorted-set-leaderboard";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";
import {
  FREE_PROPS_PREVIEW_LIMIT,
  selectUniquePlayerProps,
} from "@/lib/nfl-analytics/props-preview";
import { getEntitlements } from "@sports/types";

export const dynamic = "force-dynamic";

export const NBA_CONVICTION_CAP = 78;
export const NBA_TIER_STATUS = "TIER_B" as const;
export const NBA_READINESS_TIER = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING" as const;
export const NBA_SHADOW_BADGE = "Shadow Calibration Research" as const;

export type NbaPropMarket = "PTS" | "REB" | "AST" | "3PM" | "PRA" | "STL" | "BLK";

export interface NbaPropDefensiveMatchup {
  readonly opponentDefRating: number;
  readonly rank: number;
  readonly totalTeamsRated: number;
  readonly matchupFactor: number;
  readonly paceFactor: number;
  readonly label: "Favorable Matchup" | "Neutral Matchup" | "Tough Defense";
  readonly spotTag: string;
}

export interface NbaPropGameLogEntry {
  readonly date: string;
  readonly opponent: string;
  readonly value: number;
  readonly hit: boolean;
}

export interface NbaPropAltLine {
  readonly line: number;
  readonly overProb: number;
  readonly underProb: number;
}

export interface NbaPropCheatsheetRow {
  readonly id: string;
  readonly gameId: string;
  readonly matchup: string;
  readonly kickoffUtc: string;
  readonly player: string;
  readonly team: string;
  readonly opponent: string;
  readonly market: NbaPropMarket | string;
  readonly line: number;
  readonly side: "OVER" | "UNDER";
  readonly americanOdds: number;
  readonly fairLine: number | null;
  readonly sharpFairProb: number;
  readonly modelProb: number;
  readonly edgePct: number;
  readonly evPct: number;
  readonly l5HitRate: number | null;
  readonly l10HitRate: number | null;
  readonly l5GameLogs: readonly NbaPropGameLogEntry[];
  readonly l10GameLogs: readonly NbaPropGameLogEntry[];
  readonly altLines: readonly NbaPropAltLine[];
  readonly sampleGames: number;
  readonly defensiveMatchup: NbaPropDefensiveMatchup;
  readonly conviction: number;
  readonly convictionDisplay: string;
  readonly tierStatus: typeof NBA_TIER_STATUS;
  readonly readinessTier: typeof NBA_READINESS_TIER;
  readonly badge: typeof NBA_SHADOW_BADGE;
  readonly isPaperPlay: boolean;
  readonly statusLabel: string;
  readonly reason: string;
}

export interface NbaPropsApiPayload {
  readonly ok: boolean;
  readonly unlocked?: boolean;
  readonly hiddenCount?: number;
  readonly sport: "NBA";
  readonly slateDate: string;
  readonly generatedAtUtc: string;
  readonly tierStatus: typeof NBA_TIER_STATUS;
  readonly readinessTier: typeof NBA_READINESS_TIER;
  readonly badge: typeof NBA_SHADOW_BADGE;
  readonly convictionCap: number;
  readonly sleepWindow: {
    readonly active: boolean;
    readonly enforced: boolean;
    readonly windowUtc: string;
    readonly windowCt: string;
    readonly neonTouched: boolean;
  };
  readonly counts: {
    readonly total: number;
    readonly paperPlays: number;
    readonly byMarket: Readonly<Record<string, number>>;
  };
  readonly rows: readonly NbaPropCheatsheetRow[];
}

interface RawSummaryGame {
  readonly game_id?: string;
  readonly matchup?: string;
  readonly kickoff_utc?: string;
  readonly dossier_rel_path?: string;
}

interface RawWorkflowSummary {
  readonly slate_date?: string;
  readonly generated_at_utc?: string;
  readonly readiness_tier?: string;
  readonly games?: readonly RawSummaryGame[];
}

interface RawPropEvaluation {
  readonly pickId?: string;
  readonly gameId?: string;
  readonly matchup?: string;
  readonly kickoff_utc?: string;
  readonly market_group?: string;
  readonly market?: string;
  readonly line?: number | null;
  readonly player_name?: string | null;
  readonly prop_family?: string | null;
  readonly selection?: string;
  readonly american_odds?: number;
  readonly p_model?: number;
  readonly p_analytic?: number;
  readonly p_market_fair?: number;
  readonly edge?: number;
  readonly ev_pct?: number;
  readonly conviction_score?: number;
  readonly decision?: string;
  readonly l5_hit_rate?: number | null;
  readonly l10_hit_rate?: number | null;
  readonly analytic_meta?: {
    readonly causal_games_n?: number;
    readonly pace_ratio?: number;
    readonly matchup_ratio?: number;
    readonly minutes_ratio?: number;
  };
}

interface RawDossier {
  readonly game_id?: string;
  readonly away_team?: string;
  readonly home_team?: string;
  readonly matchup?: string;
  readonly kickoff_utc?: string;
  readonly stage1_26_layer_context?: {
    readonly l01_schedule?: {
      readonly home_is_b2b?: boolean;
      readonly away_is_b2b?: boolean;
      readonly home_rest_days?: number;
      readonly away_rest_days?: number;
    };
    readonly l03_efficiency?: {
      readonly home_drtg_adj?: number;
      readonly away_drtg_adj?: number;
    };
  };
  readonly stage5_pinnacle_487?: {
    readonly evaluations?: readonly RawPropEvaluation[];
  };
}

interface Raw360Offer {
  readonly player_name?: string;
  readonly team?: string;
  readonly prop_family?: string;
  readonly nba02_survival?: {
    readonly mu_scaled?: number;
  };
}

interface Raw360Receipt {
  readonly player_props?: {
    readonly offers?: readonly Raw360Offer[];
  };
}

interface RawStage0Truth {
  readonly team_allowlists?: Readonly<Record<string, readonly string[]>>;
}

interface RawPlayerLogGame {
  readonly game_date?: string;
  readonly opponent?: string;
  readonly PTS?: number;
  readonly REB?: number;
  readonly AST?: number;
  readonly "3PM"?: number;
  readonly PRA?: number;
  readonly STL?: number;
  readonly BLK?: number;
}

interface RawPlayerL10Entry {
  readonly name?: string;
  readonly team?: string;
  readonly games?: readonly RawPlayerLogGame[];
}

interface RawPlayerL10File {
  readonly players?: Readonly<Record<string, RawPlayerL10Entry>>;
}

interface RawActiveSlateBundle {
  readonly summary?: RawWorkflowSummary | null;
  readonly dossiers?: readonly RawDossier[] | null;
  readonly stage0?: RawStage0Truth | null;
  readonly l10_logs?: RawPlayerL10File | null;
  readonly league_team_drtg?: Readonly<Record<string, number>> | null;
}

const NBA_30_TEAM_BASELINE_DRTG: Readonly<Record<string, number>> = {
  ATL: 109.42,
  BKN: 121.1,
  BOS: 107.23,
  CHA: 115.81,
  CHI: 118.94,
  CLE: 117.95,
  DAL: 113.2,
  DEN: 116.04,
  DET: 108.3,
  GSW: 113.28,
  HOU: 112.46,
  IND: 113.9,
  LAC: 116.29,
  LAL: 112.22,
  MEM: 111.53,
  MIA: 116.14,
  MIL: 119.25,
  MIN: 105.73,
  NOP: 117.94,
  NYK: 110.67,
  OKC: 112.64,
  ORL: 114.3,
  PHI: 113.83,
  PHX: 116.64,
  POR: 110.83,
  SAC: 120.01,
  SAS: 107.86,
  TOR: 114.12,
  UTA: 114.71,
  WAS: 117.71,
};

function resolveRepoFile(relPath: string): string | null {
  const candidates = [
    path.resolve(process.cwd(), relPath),
    path.resolve(process.cwd(), "..", relPath),
    path.resolve(process.cwd(), "..", "..", relPath),
  ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  return null;
}

function readJsonSafe<T>(relPath: string): T | null {
  const resolved = resolveRepoFile(relPath);
  if (!resolved) return null;
  try {
    return JSON.parse(fs.readFileSync(resolved, "utf-8")) as T;
  } catch {
    return null;
  }
}

function asciiClean(raw: string): string {
  return raw
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^\x20-\x7E]/g, "")
    .trim();
}

const ESPN_TO_STANDARD_NBA_TEAM: Readonly<Record<string, string>> = {
  GS: "GSW",
  NY: "NYK",
  NO: "NOP",
  SA: "SAS",
  UTAH: "UTA",
  WSH: "WAS",
};

export function normalizeNbaTeamAbbr(raw: string): string {
  const cleaned = asciiClean(raw).toUpperCase();
  return ESPN_TO_STANDARD_NBA_TEAM[cleaned] ?? cleaned;
}

export function getCurrentUsSlateDate(now: Date = new Date()): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/New_York",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(now);
  const y = parts.find((p) => p.type === "year")?.value ?? "1970";
  const m = parts.find((p) => p.type === "month")?.value ?? "01";
  const d = parts.find((p) => p.type === "day")?.value ?? "01";
  return `${y}-${m}-${d}`;
}

export function normalizePlayerKey(raw: string): string {
  return asciiClean(raw)
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\s+(?:jr|sr|ii|iii|iv|v)$/, "");
}

export function clampConviction(raw: number | null | undefined): number {
  if (typeof raw !== "number" || !Number.isFinite(raw)) {
    return 50;
  }
  return Math.min(NBA_CONVICTION_CAP, Math.max(0, Math.round(raw)));
}

function parseSide(selection: string | undefined): "OVER" | "UNDER" {
  const upper = (selection ?? "").toUpperCase();
  return upper.includes("UNDER") ? "UNDER" : "OVER";
}

function round1(val: number): number {
  return Math.round(val * 10) / 10;
}

function round4(val: number): number {
  return Math.round(val * 10000) / 10000;
}

export function computeFairLine(muScaled: number | null | undefined): number | null {
  if (typeof muScaled === "number" && Number.isFinite(muScaled) && muScaled > 0) {
    return round1(muScaled);
  }
  return null;
}

export function computeHitRatePct(explicitRate: number | null | undefined): number | null {
  if (typeof explicitRate === "number" && Number.isFinite(explicitRate)) {
    const pct = explicitRate <= 1 ? explicitRate * 100 : explicitRate;
    return Math.min(100, Math.max(0, Math.round(pct)));
  }
  return null;
}

const DEFAULT_MARKET_SIGMA: Readonly<Record<string, number>> = {
  PTS: 6.5,
  PRA: 9.0,
  REB: 2.8,
  AST: 2.4,
  "3PM": 1.4,
  STL: 0.9,
  BLK: 0.8,
};

function normalCdf(z: number): number {
  // Abramowitz & Stegun 7.1.26 erf approximation
  const sign = z < 0 ? -1 : 1;
  const x = Math.abs(z) / Math.SQRT2;
  const t = 1 / (1 + 0.3275911 * x);
  const y =
    1 -
    (((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t +
      0.254829592) *
      t) *
      Math.exp(-x * x);
  return 0.5 * (1 + sign * y);
}

function negBinPmf(k: number, mu: number, r: number): number {
  if (k < 0 || mu <= 0 || r <= 0) {
    return k === 0 && mu <= 0 ? 1.0 : 0.0;
  }
  const p = r / (r + mu);
  let logComb = 0;
  for (let i = 0; i < k; i += 1) {
    logComb += Math.log((r + i) / (i + 1));
  }
  return Math.exp(logComb + r * Math.log(p) + k * Math.log(1 - p));
}

function computeSampleStats(values: readonly number[]): {
  mean: number;
  variance: number;
  sigma: number;
} {
  const n = values.length;
  const mean = values.reduce((acc, v) => acc + v, 0) / n;
  const sq = values.reduce((acc, v) => acc + (v - mean) * (v - mean), 0);
  const variance = n > 1 ? sq / (n - 1) : 0;
  const sigma = Math.max(0.75, Math.sqrt(Math.max(0, variance)));
  return { mean, variance, sigma };
}

function survivalOverProb(
  threshold: number,
  mean: number,
  variance: number,
  sigma: number,
  market: string,
): number {
  const useNegBin =
    mean > 0 &&
    variance > mean * 1.02 &&
    market !== "PTS" &&
    market !== "PRA";

  if (useNegBin) {
    const r = Math.min(50, Math.max(0.5, (mean * mean) / (variance - mean)));
    const kFloor = Math.floor(threshold);
    let pLe = 0;
    for (let k = 0; k <= Math.max(0, kFloor); k += 1) {
      pLe += negBinPmf(k, mean, r);
    }
    const pOver = Math.max(0.01, Math.min(0.99, 1 - pLe));
    return pOver;
  }

  const z = (threshold - mean) / Math.max(0.75, sigma);
  const pOver = 1 - normalCdf(z);
  return Math.max(0.01, Math.min(0.99, pOver));
}

export function computeEmpiricalFairLine(
  values: readonly number[],
  market: string,
): number | null {
  if (values.length < 5) return null;
  const { mean, variance, sigma } = computeSampleStats(values);
  if (!Number.isFinite(mean) || mean <= 0) return null;

  const useNegBin =
    variance > mean * 1.02 &&
    market !== "PTS" &&
    market !== "PRA";

  if (useNegBin) {
    const r = Math.min(50, Math.max(0.5, (mean * mean) / (variance - mean)));
    let cdf = 0;
    const maxK = Math.max(20, Math.ceil(mean * 4 + 10));
    for (let k = 0; k <= maxK; k += 1) {
      const prevCdf = cdf;
      cdf += negBinPmf(k, mean, r);
      if (cdf >= 0.5) {
        const span = Math.max(1e-6, cdf - prevCdf);
        const frac = (0.5 - prevCdf) / span;
        return round1(Math.max(0.5, k - 0.5 + frac));
      }
    }
  }

  // Normal survival median equals mean; keep positive floor for display
  return round1(Math.max(0.5, mean + 0 * sigma));
}

export function computeAltLines(params: {
  line: number;
  market: string;
  values: readonly number[];
  fairLine: number | null;
}): NbaPropAltLine[] {
  const { line, market, values, fairLine } = params;
  const offsets = [-2, -1, 0, 1, 2];
  const seen = new Set<number>();
  const targets: number[] = [];
  for (const offset of offsets) {
    const candidate = round1(Math.max(0.5, line + offset));
    if (!seen.has(candidate)) {
      seen.add(candidate);
      targets.push(candidate);
    }
  }
  targets.sort((a, b) => a - b);

  const hasSample = values.length >= 5;
  const stats = hasSample ? computeSampleStats(values) : null;
  const fallbackMean = fairLine !== null && fairLine > 0 ? fairLine : line;
  const fallbackSigma = DEFAULT_MARKET_SIGMA[market] ?? Math.max(1.5, line * 0.25);

  return targets.map((altLine) => {
    const rawOver =
      stats !== null
        ? survivalOverProb(altLine, stats.mean, stats.variance, stats.sigma, market)
        : survivalOverProb(
            altLine,
            fallbackMean,
            fallbackSigma * fallbackSigma,
            fallbackSigma,
            market,
          );
    const overProb = round4(rawOver);
    const underProb = round4(1 - overProb);
    return {
      line: altLine,
      overProb,
      underProb,
    };
  });
}

function extractStatValue(game: RawPlayerLogGame, market: string): number | null {
  switch (market) {
    case "PTS":
      return typeof game.PTS === "number" && Number.isFinite(game.PTS) ? game.PTS : null;
    case "REB":
      return typeof game.REB === "number" && Number.isFinite(game.REB) ? game.REB : null;
    case "AST":
      return typeof game.AST === "number" && Number.isFinite(game.AST) ? game.AST : null;
    case "3PM":
      return typeof game["3PM"] === "number" && Number.isFinite(game["3PM"]) ? game["3PM"] : null;
    case "PRA":
      return typeof game.PRA === "number" && Number.isFinite(game.PRA) ? game.PRA : null;
    case "STL":
      return typeof game.STL === "number" && Number.isFinite(game.STL) ? game.STL : null;
    case "BLK":
      return typeof game.BLK === "number" && Number.isFinite(game.BLK) ? game.BLK : null;
    default:
      return null;
  }
}

export function isPropLineHit(value: number, line: number, side: "OVER" | "UNDER"): boolean {
  return side === "OVER" ? value > line : value < line;
}

function buildStatusLabel(decision: string | undefined): {
  isPaperPlay: boolean;
  statusLabel: string;
} {
  if (decision === "PAPER_PLAY") {
    return { isPaperPlay: true, statusLabel: "Paper Candidate" };
  }
  if (decision === "PASS_MODEL_DIVERGENCE_AUDIT") {
    return { isPaperPlay: false, statusLabel: "Divergence Hold" };
  }
  if (decision === "PASS_DOTAN_MODEL_COMBO_DISAGREEMENT") {
    return { isPaperPlay: false, statusLabel: "Split Signal Hold" };
  }
  if (decision === "PASS_TRAP_BLOCKER_1_OOS_PENDING") {
    return { isPaperPlay: false, statusLabel: "Sample Gate Hold" };
  }
  return { isPaperPlay: false, statusLabel: "Pass" };
}

export function buildHumanReason(params: {
  player: string;
  team: string;
  opponent: string;
  market: string;
  side: "OVER" | "UNDER";
  line: number;
  fairLine: number | null;
  paceFactor: number;
  matchupFactor: number;
  oppDefRating: number;
  defRank?: number;
  oppB2b: boolean;
  sampleGames: number;
}): string {
  const parts: string[] = [];
  if (params.fairLine === null) {
    const sideLabel = params.side === "OVER" ? "over" : "under";
    parts.push(
      `${params.player} (${params.team}) grades on the ${sideLabel} ${params.line} ${params.market} matchup vs ${params.opponent}.`,
    );
  } else {
    const directionWord =
      params.fairLine > params.line + 0.05
        ? "above"
        : params.fairLine < params.line - 0.05
          ? "below"
          : "in line with";
    parts.push(
      `${params.player} (${params.team}) projects around ${params.fairLine.toFixed(1)} ${params.market}, ${directionWord} the ${params.line} line vs ${params.opponent}.`,
    );
  }

  if (params.oppB2b) {
    parts.push(`${params.opponent} enters on a back-to-back.`);
  } else if (params.paceFactor >= 1.02) {
    parts.push("Faster projected game pace boosts possession volume.");
  } else if (params.paceFactor <= 0.98) {
    parts.push("Slower projected tempo trims total possessions.");
  }

  if (params.oppDefRating >= 115.0) {
    parts.push(`Soft defensive matchup (${params.oppDefRating.toFixed(1)} def rating).`);
  } else if (params.oppDefRating <= 111.5) {
    parts.push(`Tough defensive matchup (${params.oppDefRating.toFixed(1)} def rating).`);
  } else if (params.defRank !== undefined && params.defRank >= 21) {
    parts.push(`Soft defensive matchup (${params.oppDefRating.toFixed(1)} def rating).`);
  } else if (params.defRank !== undefined && params.defRank <= 10) {
    parts.push(`Tough defensive matchup (${params.oppDefRating.toFixed(1)} def rating).`);
  } else if (params.sampleGames > 0) {
    parts.push(`Backed by ${params.sampleGames} recent logged appearances.`);
  }

  return asciiClean(parts.join(" "));
}

export interface NbaPropsDataOverrides {
  readonly summary?: RawWorkflowSummary | null;
  readonly dossiers?: readonly RawDossier[] | null;
  readonly stage0Truth?: RawStage0Truth | null;
  readonly l10Logs?: RawPlayerL10File | null;
  readonly leagueTeamDrtg?: Readonly<Record<string, number>> | null;
  readonly neonTouched?: boolean;
}

export function buildNbaPropsPayload(
  request?: Request | null,
  overrides?: NbaPropsDataOverrides,
): NbaPropsApiPayload {
  const now = new Date();
  const forceParam = extractForceParam(request);
  const sleepWindowActive = isNeonSleepWindow(now, forceParam);
  const sleepWindowEnforced = shouldEnforceNeonSleepWindow();

  const activeBundle = readJsonSafe<RawActiveSlateBundle>(
    "data/engine/nba/nba_active_slate_bundle.json",
  );
  const summary =
    overrides?.summary ??
    activeBundle?.summary ??
    readJsonSafe<RawWorkflowSummary>(
      "data/engine/nba/nba_connected_workflow_latest_summary.json",
    );
  const slateDate = asciiClean(summary?.slate_date ?? "");
  const currentUsSlateDate = getCurrentUsSlateDate(now);
  if (slateDate && slateDate < currentUsSlateDate) {
    return {
      ok: true,
      sport: "NBA",
      slateDate,
      generatedAtUtc: asciiClean(summary?.generated_at_utc ?? ""),
      tierStatus: NBA_TIER_STATUS,
      readinessTier: NBA_READINESS_TIER,
      badge: NBA_SHADOW_BADGE,
      convictionCap: NBA_CONVICTION_CAP,
      sleepWindow: {
        active: sleepWindowActive,
        enforced: sleepWindowEnforced,
        windowUtc: "08:30-12:30 UTC",
        windowCt: "02:30-06:30 CT",
        neonTouched: Boolean(overrides?.neonTouched),
      },
      counts: {
        total: 0,
        paperPlays: 0,
        byMarket: {},
      },
      rows: [],
    };
  }

  const stage0Truth =
    overrides?.stage0Truth ??
    activeBundle?.stage0 ??
    readJsonSafe<RawStage0Truth>("data/nba/stage0_truth_latest.json");
  const receipt360 = readJsonSafe<Raw360Receipt>("data/nba/nba_360_board_sample_receipt.json");
  const l10LogsFile =
    overrides?.l10Logs ??
    activeBundle?.l10_logs ??
    readJsonSafe<RawPlayerL10File>("data/nba/nba_player_l10_logs.json");

  const playerLogsMap = l10LogsFile?.players ?? {};

  const allowlists = stage0Truth?.team_allowlists ?? {};
  const playerTeamMap = new Map<string, Set<string>>();
  for (const [rawTeamAbbr, players] of Object.entries(allowlists)) {
    const teamAbbr = normalizeNbaTeamAbbr(rawTeamAbbr);
    for (const p of players) {
      const key = normalizePlayerKey(p);
      if (!playerTeamMap.has(key)) {
        playerTeamMap.set(key, new Set());
      }
      playerTeamMap.get(key)?.add(teamAbbr);
    }
  }

  const offerEnrichMap = new Map<string, { team?: string; muScaled?: number }>();
  for (const offer of receipt360?.player_props?.offers ?? []) {
    if (!offer.player_name || !offer.prop_family) continue;
    const key = `${normalizePlayerKey(offer.player_name)}|${offer.prop_family.toUpperCase()}`;
    offerEnrichMap.set(key, {
      team: offer.team ? normalizeNbaTeamAbbr(offer.team) : undefined,
      muScaled: offer.nba02_survival?.mu_scaled,
    });
  }

  const dossiers: RawDossier[] = [];
  if (overrides?.dossiers && overrides.dossiers.length > 0) {
    dossiers.push(...overrides.dossiers);
  } else if (Array.isArray(activeBundle?.dossiers) && activeBundle.dossiers.length > 0) {
    dossiers.push(...activeBundle.dossiers);
  } else {
    for (const g of summary?.games ?? []) {
      if (!g.dossier_rel_path) continue;
      const dossier = readJsonSafe<RawDossier>(g.dossier_rel_path);
      if (dossier) {
        dossiers.push(dossier);
      }
    }
  }

  // Compute league-wide defensive rating ranks across all 30 lake teams (1 = lowest/best DRtg).
  const teamDefRatings = new Map<string, number>();
  for (const [abbr, drtg] of Object.entries(NBA_30_TEAM_BASELINE_DRTG)) {
    teamDefRatings.set(normalizeNbaTeamAbbr(abbr), drtg);
  }
  const leagueDrtgOverlay = overrides?.leagueTeamDrtg ?? activeBundle?.league_team_drtg ?? null;
  if (leagueDrtgOverlay) {
    for (const [abbr, drtg] of Object.entries(leagueDrtgOverlay)) {
      if (typeof drtg === "number" && Number.isFinite(drtg)) {
        teamDefRatings.set(normalizeNbaTeamAbbr(abbr), drtg);
      }
    }
  }
  for (const d of dossiers) {
    const eff = d.stage1_26_layer_context?.l03_efficiency;
    if (d.home_team && typeof eff?.home_drtg_adj === "number") {
      teamDefRatings.set(normalizeNbaTeamAbbr(d.home_team), eff.home_drtg_adj);
    }
    if (d.away_team && typeof eff?.away_drtg_adj === "number") {
      teamDefRatings.set(normalizeNbaTeamAbbr(d.away_team), eff.away_drtg_adj);
    }
  }
  const sortedDefTeams = [...teamDefRatings.entries()].sort((a, b) => a[1] - b[1]);
  const defRankMap = new Map<string, number>();
  sortedDefTeams.forEach(([teamAbbr], idx) => {
    defRankMap.set(teamAbbr, idx + 1);
  });
  const totalTeamsRated = Math.max(sortedDefTeams.length, 1);

  const rows: NbaPropCheatsheetRow[] = [];

  for (const dossier of dossiers) {
    const awayTeam = normalizeNbaTeamAbbr(dossier.away_team ?? "AWY");
    const homeTeam = normalizeNbaTeamAbbr(dossier.home_team ?? "HOM");
    const matchup =
      awayTeam && homeTeam
        ? `${awayTeam}@${homeTeam}`
        : asciiClean(dossier.matchup ?? `${awayTeam}@${homeTeam}`);
    const kickoffUtc = dossier.kickoff_utc ?? "";
    const schedule = dossier.stage1_26_layer_context?.l01_schedule;
    const eff = dossier.stage1_26_layer_context?.l03_efficiency;

    for (const ev of dossier.stage5_pinnacle_487?.evaluations ?? []) {
      if (ev.market_group !== "PLAYER_PROP") continue;
      if (!ev.player_name || !ev.prop_family || ev.line == null) continue;

      const player = asciiClean(ev.player_name);
      const market = asciiClean(ev.prop_family.toUpperCase());
      const normPlayer = normalizePlayerKey(player);
      const enrich = offerEnrichMap.get(`${normPlayer}|${market}`);
      const logEntry = playerLogsMap[normPlayer];

      // Resolve player's team between awayTeam and homeTeam
      let team = enrich?.team ? normalizeNbaTeamAbbr(enrich.team) : "";
      if (team !== awayTeam && team !== homeTeam && logEntry?.team) {
        const logTeam = normalizeNbaTeamAbbr(logEntry.team);
        if (logTeam === awayTeam || logTeam === homeTeam) {
          team = logTeam;
        }
      }
      if (team !== awayTeam && team !== homeTeam) {
        const candidateTeams = playerTeamMap.get(normPlayer);
        if (candidateTeams?.has(homeTeam) && !candidateTeams.has(awayTeam)) {
          team = homeTeam;
        } else if (candidateTeams?.has(awayTeam) && !candidateTeams.has(homeTeam)) {
          team = awayTeam;
        } else {
          team = awayTeam;
        }
      }
      const isHome = team === homeTeam;
      const opponent = isHome ? awayTeam : homeTeam;

      const oppDefRating = isHome
        ? (eff?.away_drtg_adj ?? 112.0)
        : (eff?.home_drtg_adj ?? 112.0);
      const oppB2b = isHome
        ? Boolean(schedule?.away_is_b2b)
        : Boolean(schedule?.home_is_b2b);

      const paceFactor = Number((ev.analytic_meta?.pace_ratio ?? 1.0).toFixed(2));
      const matchupFactor = Number((ev.analytic_meta?.matchup_ratio ?? 1.0).toFixed(2));

      const side = parseSide(ev.selection);
      const line = Number(ev.line);
      const edge = ev.edge ?? 0;

      const rawGames = (logEntry?.games ?? []).slice(0, 10);
      const l10GameLogs: NbaPropGameLogEntry[] = [];
      for (const g of rawGames) {
        const val = extractStatValue(g, market);
        if (val === null) continue;
        l10GameLogs.push({
          date: asciiClean(g.game_date ?? ""),
          opponent: normalizeNbaTeamAbbr(g.opponent ?? ""),
          value: val,
          hit: isPropLineHit(val, line, side),
        });
      }
      // Display L5 oldest-to-newest left-to-right for the bar chart
      const l5GameLogs = l10GameLogs.slice(0, 5).reverse();
      const l10Values = l10GameLogs.map((g) => g.value);

      const sampleGames = Math.max(ev.analytic_meta?.causal_games_n ?? 0, l10GameLogs.length);
      const fairLine =
        computeFairLine(enrich?.muScaled) ?? computeEmpiricalFairLine(l10Values, market);
      const altLines = computeAltLines({
        line,
        market,
        values: l10Values,
        fairLine,
      });

      const computedL5 =
        l10GameLogs.length >= 5
          ? Math.round(
              (l10GameLogs.slice(0, 5).filter((g) => g.hit).length / 5) * 100,
            )
          : null;
      const computedL10 =
        l10GameLogs.length >= 10
          ? Math.round(
              (l10GameLogs.slice(0, 10).filter((g) => g.hit).length / 10) * 100,
            )
          : null;

      const l5HitRate = computeHitRatePct(ev.l5_hit_rate) ?? computedL5;
      const l10HitRate = computeHitRatePct(ev.l10_hit_rate) ?? computedL10;

      const defRank = defRankMap.get(opponent) ?? Math.ceil(totalTeamsRated / 2);
      const defLabel: NbaPropDefensiveMatchup["label"] =
        oppDefRating >= 115.0
          ? "Favorable Matchup"
          : oppDefRating <= 111.5
            ? "Tough Defense"
            : defRank >= 21
              ? "Favorable Matchup"
              : defRank <= 10
                ? "Tough Defense"
                : "Neutral Matchup";

      const spotTag = oppB2b
        ? "Opponent B2B"
        : paceFactor >= 1.02
          ? "Pace Up"
          : paceFactor <= 0.98
            ? "Pace Down"
            : isHome
              ? "Home Court"
              : "Road Spot";

      const conviction = clampConviction(ev.conviction_score);
      const { isPaperPlay, statusLabel } = buildStatusLabel(ev.decision);

      rows.push({
        id: asciiClean(ev.pickId ?? `${dossier.game_id ?? "nba"}_${normPlayer}_${market}_${side}`),
        gameId: asciiClean(ev.gameId ?? dossier.game_id ?? ""),
        matchup,
        kickoffUtc,
        player,
        team,
        opponent,
        market,
        line,
        side,
        americanOdds: ev.american_odds ?? -110,
        fairLine,
        sharpFairProb: Number((ev.p_market_fair ?? 0.5).toFixed(4)),
        modelProb: Number((ev.p_model ?? 0.5).toFixed(4)),
        edgePct: round1(edge * 100),
        evPct: round1(ev.ev_pct ?? 0),
        l5HitRate,
        l10HitRate,
        l5GameLogs,
        l10GameLogs,
        altLines,
        sampleGames,
        defensiveMatchup: {
          opponentDefRating: round1(oppDefRating),
          rank: defRank,
          totalTeamsRated,
          matchupFactor,
          paceFactor,
          label: defLabel,
          spotTag,
        },
        conviction,
        convictionDisplay: `${conviction}/100`,
        tierStatus: NBA_TIER_STATUS,
        readinessTier: NBA_READINESS_TIER,
        badge: NBA_SHADOW_BADGE,
        isPaperPlay,
        statusLabel,
        reason: buildHumanReason({
          player,
          team,
          opponent,
          market,
          side,
          line,
          fairLine,
          paceFactor,
          matchupFactor,
          oppDefRating,
          defRank,
          oppB2b,
          sampleGames,
        }),
      });
    }
  }

  rows.sort((a, b) => {
    if (a.isPaperPlay !== b.isPaperPlay) return a.isPaperPlay ? -1 : 1;
    if (b.conviction !== a.conviction) return b.conviction - a.conviction;
    return b.edgePct - a.edgePct;
  });

  const byMarket: Record<string, number> = {};
  let paperPlays = 0;
  for (const row of rows) {
    byMarket[row.market] = (byMarket[row.market] ?? 0) + 1;
    if (row.isPaperPlay) paperPlays += 1;
  }

  return {
    ok: true,
    sport: "NBA",
    slateDate: asciiClean(summary?.slate_date ?? ""),
    generatedAtUtc: asciiClean(summary?.generated_at_utc ?? ""),
    tierStatus: NBA_TIER_STATUS,
    readinessTier: NBA_READINESS_TIER,
    badge: NBA_SHADOW_BADGE,
    convictionCap: NBA_CONVICTION_CAP,
    sleepWindow: {
      active: sleepWindowActive,
      enforced: sleepWindowEnforced,
      windowUtc: "08:30-12:30 UTC",
      windowCt: "02:30-06:30 CT",
      neonTouched: Boolean(overrides?.neonTouched),
    },
    counts: {
      total: rows.length,
      paperPlays,
      byMarket,
    },
    rows,
  };
}

interface NeonSealedPacketPayloadJson {
  readonly summary?: RawWorkflowSummary | null;
  readonly dossiers?: readonly RawDossier[] | null;
  readonly stage0?: RawStage0Truth | null;
  readonly l10_logs?: RawPlayerL10File | null;
  readonly league_team_drtg?: Readonly<Record<string, number>> | null;
}

async function loadNbaPropsPacketFromNeonIfAwake(now: Date = new Date()): Promise<{
  queried: boolean;
  summary: RawWorkflowSummary | null;
  dossiers: readonly RawDossier[] | null;
  stage0Truth: RawStage0Truth | null;
  l10Logs: RawPlayerL10File | null;
  leagueTeamDrtg: Readonly<Record<string, number>> | null;
}> {
  if (isNeonSleepWindow(now) || isStubMode()) {
    return {
      queried: false,
      summary: null,
      dossiers: null,
      stage0Truth: null,
      l10Logs: null,
      leagueTeamDrtg: null,
    };
  }

  try {
    const dbClient = db as unknown as {
      nbaSealedSlatePacket?: {
        findFirst?: (args: {
          where: { windowSlot: { in: readonly string[] } };
          orderBy: unknown;
        }) => Promise<{ payloadJson?: unknown } | null>;
      };
    };
    const findFirst = dbClient.nbaSealedSlatePacket?.findFirst;
    const packet =
      typeof findFirst === "function"
        ? await findFirst({
            where: { windowSlot: { in: ["DAILY_MORNING", "daily_slate"] } },
            orderBy: [{ slateDate: "desc" }, { sealedAt: "desc" }],
          })
        : null;
    const rawPayload = packet?.payloadJson;
    if (!rawPayload || typeof rawPayload !== "object" || Array.isArray(rawPayload)) {
      return {
        queried: true,
        summary: null,
        dossiers: null,
        stage0Truth: null,
        l10Logs: null,
        leagueTeamDrtg: null,
      };
    }
    const parsed = rawPayload as NeonSealedPacketPayloadJson;
    const summary =
      parsed.summary && typeof parsed.summary === "object" ? parsed.summary : null;
    const dossiers =
      Array.isArray(parsed.dossiers) && parsed.dossiers.length > 0
        ? parsed.dossiers
        : null;
    const stage0Truth =
      parsed.stage0 && typeof parsed.stage0 === "object" ? parsed.stage0 : null;
    const l10Logs =
      parsed.l10_logs && typeof parsed.l10_logs === "object" ? parsed.l10_logs : null;
    const leagueTeamDrtg =
      parsed.league_team_drtg && typeof parsed.league_team_drtg === "object"
        ? parsed.league_team_drtg
        : null;
    return { queried: true, summary, dossiers, stage0Truth, l10Logs, leagueTeamDrtg };
  } catch {
    return {
      queried: true,
      summary: null,
      dossiers: null,
      stage0Truth: null,
      l10Logs: null,
      leagueTeamDrtg: null,
    };
  }
}

export function redactNbaPropsPayloadForFreeViewer(
  payload: NbaPropsApiPayload,
): NbaPropsApiPayload {
  const freeRows = selectUniquePlayerProps(
    payload.rows,
    (row) => row.player,
    FREE_PROPS_PREVIEW_LIMIT,
  );
  return {
    ...payload,
    unlocked: false,
    hiddenCount: Math.max(0, payload.rows.length - freeRows.length),
    rows: freeRows,
  };
}

export async function buildNbaPropsPayloadAsync(
  request?: Request | null,
): Promise<NbaPropsApiPayload> {
  const neonPacket = await loadNbaPropsPacketFromNeonIfAwake(new Date());
  return buildNbaPropsPayload(request, {
    summary: neonPacket.summary,
    dossiers: neonPacket.dossiers,
    stage0Truth: neonPacket.stage0Truth,
    l10Logs: neonPacket.l10Logs,
    leagueTeamDrtg: neonPacket.leagueTeamDrtg,
    neonTouched: neonPacket.queried,
  });
}

export async function GET(request: Request): Promise<NextResponse> {
  const sleepActive = isNeonSleepWindow(new Date(), extractForceParam(request));
  const [payload, viewer] = await Promise.all([
    buildNbaPropsPayloadAsync(request),
    sleepActive
      ? Promise.resolve(getEntitlements("FREE"))
      : getViewerEntitlements().catch(() => getEntitlements("FREE")),
  ]);
  const isPaidMember = Boolean(viewer?.canSeePremiumPicks);
  let leaderboardBackend = "skipped";
  if (payload.rows.length > 0) {
    try {
      const scope = payload.slateDate || "live";
      const entries = payload.rows.map((row) => {
        const displayConviction = Number.parseInt(row.convictionDisplay, 10);
        const conv = Number.isFinite(displayConviction) ? displayConviction : row.conviction;
        const score = Number(
          ((row.isPaperPlay ? 1000 : 0) + conv * 10 + row.edgePct).toFixed(4),
        );
        return {
          memberId: row.id,
          score,
          payload: row,
        };
      });
      const upsertRes = await Promise.race([
        upsertSortedLeaderboard({
          board: "props",
          sport: "NBA",
          scope,
          entries,
        }),
        new Promise<null>((resolve) => setTimeout(() => resolve(null), 600)),
      ]);
      if (upsertRes) {
        leaderboardBackend = upsertRes.backend;
      }
    } catch {
      leaderboardBackend = "error_skipped";
    }
  }
  const responsePayload: NbaPropsApiPayload = isPaidMember
    ? { ...payload, unlocked: true, hiddenCount: 0 }
    : redactNbaPropsPayloadForFreeViewer(payload);
  return jsonNoStore(responsePayload, {
    status: 200,
    headers: {
      "X-GSE-Leaderboard-Backend": leaderboardBackend,
    },
  });
}
