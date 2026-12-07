import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { db, isStubMode } from "@sports/db";
import { isNeonSleepWindow } from "@/lib/cron/neon-sleep-window";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";
import {
  FREE_PROPS_PREVIEW_LIMIT,
  selectUniquePlayerProps,
} from "@/lib/nfl-analytics/props-preview";
import {
  queryTopLeaderboard,
  upsertSortedLeaderboard,
} from "@/lib/cache/sorted-set-leaderboard";

export const dynamic = "force-dynamic";

export interface EvOpportunityRow {
  readonly id: string;
  readonly edge_type: string;
  readonly sport: string;
  readonly book: string;
  readonly compare_book?: string;
  readonly player_name: string;
  readonly team: string;
  readonly stat_display: string;
  readonly stat_key: string;
  readonly direction: string;
  readonly line?: number;
  readonly soft_line: number;
  readonly sharp_line: number;
  readonly line_gap?: number;
  readonly pinnacle_over_odds?: number;
  readonly pinnacle_under_odds?: number;
  readonly pinnacle_matchup_id?: number;
  readonly fair_prob: number;
  readonly conviction_score: number;
  readonly ev_5flex_pct: number;
  readonly ev_6flex_pct: number;
  readonly kelly_units: number;
  readonly snapshot_age_minutes: number | null;
  readonly start_time?: string | null;
}

export interface CorrelatedSlipRow {
  readonly sport: string;
  readonly team: string;
  readonly book: string;
  readonly correlation_rho: number;
  readonly combined_ev_score: number;
  readonly legs: readonly string[];
}

export interface EvBoardDiagnostics {
  readonly pinnacleProps: number;
  readonly prizepicksProps: number;
  readonly underdogProps: number;
  readonly pinnacleStatus: string;
  readonly prizepicksStatus: string;
  readonly underdogStatus: string;
  readonly elapsedMs: number;
}

export interface EvBoardPayload {
  readonly generated_at: string;
  readonly source?: "live" | "live_cached" | "disk_fallback" | "neon_live";
  readonly counts: {
    readonly total_edges: number;
    readonly sharp_vs_soft?: number;
    readonly cross_book_gaps?: number;
    readonly correlated_slips: number;
    readonly by_sport: Readonly<Record<string, number>>;
  };
  readonly edges: readonly EvOpportunityRow[];
  readonly correlated_slips: readonly CorrelatedSlipRow[];
  readonly diagnostics?: EvBoardDiagnostics;
}

const MEMORY_CACHE_TTL_MS = 5 * 60 * 1000;
const LAST_GOOD_LIVE_TTL_MS = 15 * 60 * 1000;
const MAX_SNAPSHOT_AGE_MINUTES = 15;
const NEON_SNAPSHOT_MAX_AGE_MINUTES = 15;
const NEON_EV_PACKET_ID = "ev_board_v1_latest";
const EV_BOARD_WINDOW_SLOTS = new Set(["EV_BOARD_LATEST", "ev_board_v1"]);
const MIN_EV_5FLEX_PCT = 3.0;

let cachedBoard: { expiresAt: number; payload: EvBoardPayload } | null = null;
let lastGoodLiveBoard: { capturedAt: number; payload: EvBoardPayload } | null = null;

export function __resetEvBoardCacheForTests(): void {
  cachedBoard = null;
  lastGoodLiveBoard = null;
}

function asciiClean(raw: string): string {
  return raw
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^\x20-\x7E]/g, "")
    .trim();
}

export function normalizeName(raw: string): string {
  return asciiClean(raw)
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ")
    .replace(/\b(jr|sr|ii|iii|iv)\b/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

const HARD_SCRATCHED_PLAYERS = new Set(["tee higgins"]);

function loadStage0NflScratchedSet(): Set<string> {
  const out = new Set<string>(HARD_SCRATCHED_PLAYERS);
  const candidates = [
    path.resolve(process.cwd(), "data", "published", "stage0_truth_active.json"),
    path.resolve(process.cwd(), "..", "..", "data", "published", "stage0_truth_active.json"),
    path.resolve(process.cwd(), "data", "nflverse", "stage0_truth_s2026_w13.json"),
    path.resolve(process.cwd(), "..", "..", "data", "nflverse", "stage0_truth_s2026_w13.json"),
    path.resolve(process.cwd(), "data", "nflverse", "stage0_truth_s2026_w12.json"),
    path.resolve(process.cwd(), "..", "..", "data", "nflverse", "stage0_truth_s2026_w12.json"),
  ];
  for (const p of candidates) {
    try {
      if (!fs.existsSync(p)) continue;
      const parsed = JSON.parse(fs.readFileSync(p, "utf-8")) as {
        excluded_players?: Array<string | { player_name?: string; name?: string }>;
        excluded_players_union?: Array<string | { player_name?: string; name?: string }>;
      };
      for (const list of [parsed.excluded_players ?? [], parsed.excluded_players_union ?? []]) {
        for (const entry of list) {
          const raw =
            typeof entry === "string"
              ? entry
              : entry?.player_name || entry?.name || "";
          const norm = normalizeName(raw);
          if (norm) out.add(norm);
        }
      }
      break;
    } catch {
      // Ignore unreadable stage0 file
    }
  }
  return out;
}

function currentUsSlateDate(nowMs: number = Date.now()): string {
  try {
    const parts = new Intl.DateTimeFormat("en-CA", {
      timeZone: "America/New_York",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).formatToParts(new Date(nowMs));
    const y = parts.find((p) => p.type === "year")?.value;
    const m = parts.find((p) => p.type === "month")?.value;
    const d = parts.find((p) => p.type === "day")?.value;
    if (y && m && d) {
      return `${y}-${m}-${d}`;
    }
  } catch {
    // Fallback to UTC date if Intl timezone unavailable
  }
  return new Date(nowMs).toISOString().slice(0, 10);
}

export function loadStage0NbaScratchedSet(
  repoRootOrRoots?: string | readonly string[],
): Set<string> {
  const out = new Set<string>();
  const todayIso = currentUsSlateDate();
  const roots =
    typeof repoRootOrRoots === "string"
      ? [repoRootOrRoots]
      : repoRootOrRoots ?? [
          process.cwd(),
          path.resolve(process.cwd(), "..", ".."),
        ];
  const candidates: string[] = [];
  for (const root of roots) {
    candidates.push(path.resolve(root, "data", "nba", `stage0_truth_${todayIso}.json`));
    candidates.push(path.resolve(root, "data", "nba", "stage0_truth_latest.json"));
    const nbaDir = path.resolve(root, "data", "nba");
    try {
      if (fs.existsSync(nbaDir)) {
        const dated = fs
          .readdirSync(nbaDir)
          .filter((f) => /^stage0_truth_\d{4}-\d{2}-\d{2}\.json$/.test(f))
          .sort()
          .reverse();
        for (const f of dated) {
          candidates.push(path.resolve(nbaDir, f));
        }
      }
    } catch {
      // Ignore unreadable nba stage0 directory
    }
  }

  const seenPaths = new Set<string>();
  for (const p of candidates) {
    if (seenPaths.has(p)) continue;
    seenPaths.add(p);
    try {
      if (!fs.existsSync(p)) continue;
      const parsed = JSON.parse(fs.readFileSync(p, "utf-8")) as {
        slate_date?: string;
        scratched_players?: Array<string | { player_name?: string; name?: string }>;
        doubtful_players?: Array<string | { player_name?: string; name?: string }>;
        book_pulled_star_names?: Array<string | { player_name?: string; name?: string }>;
      };
      const docSlateDate =
        typeof parsed.slate_date === "string" ? parsed.slate_date.trim().slice(0, 10) : "";
      if (path.basename(p) === "stage0_truth_latest.json") {
        if (!docSlateDate || docSlateDate !== todayIso) continue;
      } else if (docSlateDate && docSlateDate !== todayIso) {
        continue;
      }
      for (const bucket of [
        parsed.scratched_players,
        parsed.doubtful_players,
        parsed.book_pulled_star_names,
      ]) {
        for (const entry of bucket ?? []) {
          const raw =
            typeof entry === "string"
              ? entry
              : entry?.player_name || entry?.name || "";
          const norm = normalizeName(raw);
          if (norm) out.add(norm);
        }
      }
      break;
    } catch {
      // Ignore unreadable stage0 NBA file
    }
  }
  return out;
}

function isStartTimeFutureOrUnset(startTime: string | null | undefined, nowMs: number): boolean {
  if (!startTime) return true;
  const parsedMs = Date.parse(startTime);
  if (!Number.isFinite(parsedMs)) return true;
  return parsedMs > nowMs;
}

function computeVerifiedAgeMinutes(rawTimestamp: string | null | undefined, nowMs: number): number | null {
  if (!rawTimestamp) return null;
  const parsedMs = Date.parse(rawTimestamp);
  if (!Number.isFinite(parsedMs)) return null;
  const rawAgeMin = (nowMs - parsedMs) / 60_000;
  if (rawAgeMin < -5 || rawAgeMin >= MAX_SNAPSHOT_AGE_MINUTES) return null;
  return Math.round(Math.max(0, rawAgeMin) * 10) / 10;
}

export function sanitizeDiskPayload(
  payload: EvBoardPayload,
  nowMs: number,
  nflScratched: Set<string>,
  nbaScratched: Set<string> = new Set(),
): EvBoardPayload | null {
  const boardAgeMin = computeVerifiedAgeMinutes(payload.generated_at, nowMs);
  if (boardAgeMin === null) {
    return null;
  }

  const cleanEdges: EvOpportunityRow[] = [];
  for (const e of payload.edges) {
    if (!isStartTimeFutureOrUnset(e.start_time, nowMs)) continue;
    const normPlayer = normalizeName(e.player_name);
    if (!normPlayer || HARD_SCRATCHED_PLAYERS.has(normPlayer)) continue;
    if (e.sport === "NFL" && nflScratched.has(normPlayer)) continue;
    if (e.sport === "NBA" && nbaScratched.has(normPlayer)) continue;
    if (EXCLUDED_CROSSBOOK_STATS.has(e.stat_key)) continue;
    const validCompare =
      e.compare_book === "Pinnacle" || (e.sport === "CFB" && e.compare_book === "Underdog");
    if (e.edge_type !== "SHARP_VS_SOFT" || !validCompare) continue;
    if (typeof e.team !== "string" || e.team.trim().length === 0) continue;
    if (typeof e.soft_line !== "number" || !Number.isFinite(e.soft_line)) continue;
    if (typeof e.sharp_line !== "number" || !Number.isFinite(e.sharp_line)) continue;
    const maxFlexEv =
      typeof e.ev_5flex_pct === "number" &&
      Number.isFinite(e.ev_5flex_pct) &&
      typeof e.ev_6flex_pct === "number" &&
      Number.isFinite(e.ev_6flex_pct)
        ? Math.max(e.ev_5flex_pct, e.ev_6flex_pct)
        : Number.NaN;
    if (!Number.isFinite(maxFlexEv) || maxFlexEv < MIN_EV_5FLEX_PCT) {
      continue;
    }
    if (e.snapshot_age_minutes === null || !Number.isFinite(e.snapshot_age_minutes) || e.snapshot_age_minutes < 0) {
      continue;
    }
    const effectiveAge = Math.round(Math.max(boardAgeMin, e.snapshot_age_minutes) * 10) / 10;
    if (effectiveAge >= MAX_SNAPSHOT_AGE_MINUTES) continue;

    cleanEdges.push({
      ...e,
      line: e.soft_line,
      snapshot_age_minutes: effectiveAge,
    });
  }

  const bySport: Record<string, number> = { NFL: 0, NBA: 0, NHL: 0, CFB: 0 };
  for (const e of cleanEdges) {
    bySport[e.sport] = (bySport[e.sport] ?? 0) + 1;
  }
  const slips = buildCorrelatedSlips(cleanEdges, 8, nbaScratched);
  return {
    ...payload,
    counts: {
      total_edges: cleanEdges.length,
      sharp_vs_soft: cleanEdges.length,
      cross_book_gaps: 0,
      correlated_slips: slips.length,
      by_sport: bySport,
    },
    edges: cleanEdges,
    correlated_slips: slips,
  };
}

function readDiskEvBoard(
  nowMs: number,
  nflScratched: Set<string>,
  nbaScratched: Set<string>,
): EvBoardPayload | null {
  const candidates = [
    path.resolve(process.cwd(), "data", "ev", "live_ev_board.json"),
    path.resolve(process.cwd(), "..", "..", "data", "ev", "live_ev_board.json"),
  ];
  for (const p of candidates) {
    try {
      if (!fs.existsSync(p)) continue;
      const parsed = JSON.parse(fs.readFileSync(p, "utf-8")) as EvBoardPayload;
      if (parsed && Array.isArray(parsed.edges)) {
        return sanitizeDiskPayload(parsed, nowMs, nflScratched, nbaScratched);
      }
    } catch {
      // Ignore unreadable cache file
    }
  }
  return null;
}

export const STAT_ALIASES: Readonly<Record<string, string>> = {
  passing_yds: "pass_yds",
  passing_yards: "pass_yds",
  pass_yards: "pass_yds",
  pass_yds: "pass_yds",
  passing_tds: "pass_tds",
  pass_tds: "pass_tds",
  touchdown_passes: "pass_tds",
  passing_attempts: "pass_att",
  pass_attempts: "pass_att",
  passing_att: "pass_att",
  pass_att: "pass_att",
  passing_completions: "pass_completions",
  pass_completions: "pass_completions",
  passing_comps: "pass_completions",
  completions: "pass_completions",
  pass_comp: "pass_completions",
  passing_interceptions: "pass_ints",
  passing_ints: "pass_ints",
  pass_ints: "pass_ints",
  interceptions: "pass_ints",
  ints: "pass_ints",
  int: "pass_ints",
  rushing_yds: "rush_yds",
  rush_yards: "rush_yds",
  rushing_yards: "rush_yds",
  rush_yds: "rush_yds",
  rushing_attempts: "rush_att",
  rush_attempts: "rush_att",
  rushing_att: "rush_att",
  rush_att: "rush_att",
  carries: "rush_att",
  receiving_yds: "rec_yds",
  receiving_yards: "rec_yds",
  rec_yards: "rec_yds",
  rec_yds: "rec_yds",
  receiving_rec: "receptions",
  receptions: "receptions",
  rush_plus_rec_yds: "rush_rec_yds",
  rushing_receiving_yards: "rush_rec_yds",
  rushing_and_receiving_yds: "rush_rec_yds",
  rush_and_rec_yds: "rush_rec_yds",
  rush_receiving_yds: "rush_rec_yds",
  rush_rec_yards: "rush_rec_yds",
  rush_rec_yds: "rush_rec_yds",
  pass_rush_yds: "pass_rush_yds",
  passing_rushing_yards: "pass_rush_yds",
  passing_and_rushing_yds: "pass_rush_yds",
  passing_plus_rushing_yards: "pass_rush_yds",
  longest_reception: "long_rec",
  receiving_long: "long_rec",
  longest_rush: "long_rush",
  rushing_long: "long_rush",
  longest_completion: "long_comp",
  longest_passing_completion: "long_comp",
  passing_long: "long_comp",
  fantasy_score: "fantasy_score",
  fantasy_points: "fantasy_points",
  fp: "fp",
  points: "pts",
  pts: "pts",
  rebounds: "reb",
  rebs: "reb",
  reb: "reb",
  assists: "ast",
  asts: "ast",
  ast: "ast",
  steals: "stl",
  stl: "stl",
  blocks: "blk",
  blk: "blk",
  blks_stls: "stocks",
  blocks_steals: "stocks",
  stocks: "stocks",
  turnovers: "tov",
  tov: "tov",
  pts_rebs_asts: "pra",
  points_rebs_asts: "pra",
  points_rebounds_assists: "pra",
  pra: "pra",
  threes_made: "threes",
  three_pointers_made: "threes",
  three_points_made: "threes",
  three_pointers: "threes",
  "3pm": "threes",
  "3_pointers_made": "threes",
  "3_pt_made": "threes",
  threes: "threes",
  rebs_asts: "rebs_asts",
  rebounds_assists: "rebs_asts",
  pts_rebs: "pts_rebs",
  points_rebounds: "pts_rebs",
  pts_asts: "pts_asts",
  points_assists: "pts_asts",
  shots_on_goal: "sog",
  shots: "sog",
  sog: "sog",
  saves: "saves",
  goalie_saves: "saves",
  goals_against: "goals_allowed",
  goals_allowed: "goals_allowed",
  blocked_shots: "blocked_shots",
  goals: "goals",
  field_goals: "fg_made",
  field_goals_made: "fg_made",
  fg_made: "fg_made",
  extra_points_made: "xp_made",
  xp_made: "xp_made",
  kicking_points: "kicking_points",
  tackles_plus_assists: "tackles_assists",
  tackles_and_assists: "tackles_assists",
  tackles: "tackles",
  sacks: "sacks",
  touchdowns: "anytime_td",
  anytime_tds: "anytime_td",
  rush_rec_tds: "anytime_td",
};

// PrizePicks (full PPR) and Underdog (half PPR) use incompatible scoring rules,
// so fantasy-score line gaps across those books are scoring-format differences, not +EV.
export const EXCLUDED_CROSSBOOK_STATS = new Set(["fantasy_score", "fantasy_points", "fp"]);

export function isExcludedCrossBookStat(rawStat: string): boolean {
  return EXCLUDED_CROSSBOOK_STATS.has(normStat(rawStat));
}

export const SAME_TEAM_CORRELATIONS: Readonly<Record<string, number>> = {
  "pass_yds|rec_yds": 0.48,
  "pass_yds|receptions": 0.36,
  "pass_tds|rec_yds": 0.35,
  "pass_att|receptions": 0.34,
  "pass_completions|receptions": 0.38,
  "pass_comp|receptions": 0.38,
  "pass_tds|receptions": 0.28,
  "pts|ast": 0.24,
  "threes|ast": 0.22,
  "pra|ast": 0.20,
  "sog|pts": 0.22,
  "sog|ast": 0.18,
  "sog|goals": 0.31,
};

function lookupCorrelationRho(statA: string, statB: string): number | undefined {
  return (
    SAME_TEAM_CORRELATIONS[`${statA}|${statB}`] ??
    SAME_TEAM_CORRELATIONS[`${statB}|${statA}`]
  );
}

/** Pairs distinct teammates on the same book and direction with positive correlation rho. */
export function buildCorrelatedSlips(
  edges: readonly EvOpportunityRow[],
  maxSlips = 8,
  nbaScratched: Set<string> = new Set(),
): CorrelatedSlipRow[] {
  const byTeam = new Map<string, EvOpportunityRow[]>();
  for (const edge of edges) {
    const normPlayer = normalizeName(edge.player_name);
    if (HARD_SCRATCHED_PLAYERS.has(normPlayer)) continue;
    if (edge.sport.toUpperCase() === "NBA" && nbaScratched.has(normPlayer)) continue;
    const team = (edge.team || "").trim().toUpperCase();
    if (!team) continue;
    const key = `${edge.sport.toUpperCase()}|${team}`;
    const group = byTeam.get(key);
    if (group) group.push(edge);
    else byTeam.set(key, [edge]);
  }

  const bestByPair = new Map<string, CorrelatedSlipRow>();
  for (const [groupKey, group] of byTeam.entries()) {
    if (group.length < 2) continue;
    const [sport, team] = groupKey.split("|");
    for (let i = 0; i < group.length; i += 1) {
      for (let j = i + 1; j < group.length; j += 1) {
        const a = group[i];
        const b = group[j];
        if (!a || !b) continue;
        if (a.player_name === b.player_name || a.book !== b.book || a.direction !== b.direction) {
          continue;
        }
        const rho = lookupCorrelationRho(a.stat_key, b.stat_key);
        if (!rho || rho <= 0) continue;

        const avgEv = (a.ev_5flex_pct + b.ev_5flex_pct) / 2;
        const combinedEvScore = Math.round((avgEv + rho * 8.0) * 100) / 100;
        const pairKey = [a.player_name, b.player_name].sort().join("|") + "|" + a.book;
        const candidate: CorrelatedSlipRow = {
          sport: sport ?? a.sport.toUpperCase(),
          team: team ?? a.team.toUpperCase(),
          book: a.book,
          correlation_rho: rho,
          combined_ev_score: combinedEvScore,
          legs: [
            `${a.player_name} ${a.direction} ${a.soft_line} ${a.stat_display}`,
            `${b.player_name} ${b.direction} ${b.soft_line} ${b.stat_display}`,
          ],
        };
        const prev = bestByPair.get(pairKey);
        if (!prev || candidate.combined_ev_score > prev.combined_ev_score) {
          bestByPair.set(pairKey, candidate);
        }
      }
    }
  }

  return [...bestByPair.values()]
    .sort((a, b) => b.combined_ev_score - a.combined_ev_score)
    .slice(0, maxSlips);
}

export function normStat(raw: string, sport = ""): string {
  let k = asciiClean(raw)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/_incl_overtime$/g, "")
    .replace(/^total_/g, "")
    .replace(/^_+|_+$/g, "");
  if (sport === "NFL" && k === "assists") {
    return "def_assists";
  }
  k = STAT_ALIASES[k] ?? k;
  return k;
}

export const SPORT_STAT_DISCRETE_DISPERSION_R: Readonly<Record<string, number>> = {
  "NHL|pts": 3.5,
  "NHL|ast": 3.0,
  "NHL|goals": 4.5,
  "NHL|sog": 5.8,
  "NHL|saves": 16.0,
  "NHL|blocked_shots": 4.0,
};

export const DISCRETE_DISPERSION_R: Readonly<Record<string, number>> = {
  receptions: 5.5,
  pass_tds: 8.0,
  pass_ints: 10.0,
  ints: 10.0,
  rush_att: 7.5,
  pass_att: 14.0,
  pass_completions: 12.0,
  pass_comp: 12.0,
  threes: 4.2,
  sog: 5.8,
  goals: 4.5,
  saves: 16.0,
  reb: 8.5,
  ast: 6.5,
  stl: 2.8,
  blk: 2.4,
  stocks: 3.4,
  tov: 4.5,
  fg_made: 5.0,
};

const CONTINUOUS_SIGMA: Readonly<Record<string, number>> = {
  pass_yds: 64.0,
  rec_yds: 28.0,
  rush_yds: 24.0,
  rush_rec_yds: 31.0,
  pts: 6.8,
  pra: 9.2,
};

const FLEX_PAYOUT_TABLE: Readonly<Record<number, Readonly<Record<number, number>>>> = {
  6: { 6: 25.0, 5: 2.0, 4: 0.4 },
  5: { 5: 10.0, 4: 2.0, 3: 0.4 },
  4: { 4: 5.0, 3: 1.5 },
  3: { 3: 2.25, 2: 1.25 },
  2: { 2: 3.0 },
  1: { 1: 1.0, 0: 1.0 },
  0: { 0: 1.0 },
};

export function computeHomogeneousFlexSlipRoiPct(
  nLegs: 5 | 6,
  pWinCond: number,
  pPushInt: number = 0.0,
  pReboot: number = 0.01,
  legMultiplier: number = 1.0,
): number {
  const pPush = Math.max(0.0, pPushInt);
  const pReb = Math.max(0.0, pReboot);
  const pVoid = Math.max(0.0, Math.min(0.95, pPush + pReb));
  const pWinRaw = pWinCond * Math.max(0.0, 1.0 - pPush - pReb);
  const pWin = Math.max(0.0, Math.min(1.0 - pVoid, pWinRaw));
  const pLoss = Math.max(0.0, 1.0 - pWin - pVoid);

  let dp = new Map<string, number>([["0,0", 1.0]]);
  for (let i = 0; i < nLegs; i += 1) {
    const nxt = new Map<string, number>();
    for (const [key, mass] of dp.entries()) {
      const [actStr, wStr] = key.split(",");
      const act = Number(actStr);
      const w = Number(wStr);
      if (pWin > 0) {
        const kw = `${act + 1},${w + 1}`;
        nxt.set(kw, (nxt.get(kw) ?? 0) + mass * pWin);
      }
      if (pLoss > 0) {
        const kl = `${act + 1},${w}`;
        nxt.set(kl, (nxt.get(kl) ?? 0) + mass * pLoss);
      }
      if (pVoid > 0) {
        const kv = `${act},${w}`;
        nxt.set(kv, (nxt.get(kv) ?? 0) + mass * pVoid);
      }
    }
    dp = nxt;
  }

  let expectedReturn = 0.0;
  for (const [key, mass] of dp.entries()) {
    const [actStr, wStr] = key.split(",");
    const mult = FLEX_PAYOUT_TABLE[Number(actStr)]?.[Number(wStr)] ?? 0.0;
    expectedReturn += mass * mult;
  }
  const scaledReturn = expectedReturn * Math.pow(legMultiplier, nLegs);
  return (scaledReturn - 1.0) * 100.0;
}

function negBinPmf(k: number, mu: number, r: number): number {
  if (k < 0 || mu <= 0) {
    return k === 0 && mu <= 0 ? 1.0 : 0.0;
  }
  const p = r / (r + mu);
  let logComb = 0;
  for (let i = 0; i < k; i += 1) {
    logComb += Math.log((r + i) / (i + 1));
  }
  return Math.exp(logComb + r * Math.log(p) + k * Math.log(1.0 - p));
}

/** BK-524 Sport x Stat Scale-Aware Discrete NegBin / Logistic-t6 Line-Gap Pricing */
function computeScaleAwareConditionalWinProb(
  statKey: string,
  softLine: number,
  sharpLine: number,
  direction: "OVER" | "UNDER",
  sharpFairOverAtSharpLine: number,
  sport: string = "",
): { pWinCond: number; pPush: number } {
  const isIntegerLine = Math.abs(softLine - Math.round(softLine)) < 1e-6;
  const sportKey = `${sport.toUpperCase().trim()}|${statKey}`;
  const r = SPORT_STAT_DISCRETE_DISPERSION_R[sportKey] ?? DISCRETE_DISPERSION_R[statKey];
  let pOver = 0.5;
  let pUnder = 0.5;
  let pPush = 0.0;

  if (r !== undefined) {
    const pTarget = Math.min(0.92, Math.max(0.08, sharpFairOverAtSharpLine));
    const sharpIsInt = Math.abs(sharpLine - Math.round(sharpLine)) < 1e-6;
    const condOverAtSharp = (muCand: number): number => {
      if (sharpIsInt) {
        const ks = Math.max(0, Math.round(sharpLine));
        let pLt = 0;
        for (let k = 0; k < ks; k += 1) pLt += negBinPmf(k, muCand, r);
        const pEq = negBinPmf(ks, muCand, r);
        const pGt = Math.max(0, 1.0 - pLt - pEq);
        return pGt / Math.max(1e-9, pGt + pLt);
      }
      const kf = Math.floor(sharpLine);
      let pLe = 0;
      for (let k = 0; k <= kf; k += 1) pLe += negBinPmf(k, muCand, r);
      return Math.max(0, 1.0 - pLe);
    };

    let loM = 0.05;
    let hiM = Math.max(15.0, sharpLine * 3.0 + 10.0);
    for (let iter = 0; iter < 40; iter += 1) {
      const midM = 0.5 * (loM + hiM);
      if (condOverAtSharp(midM) < pTarget) loM = midM;
      else hiM = midM;
    }
    const mu = 0.5 * (loM + hiM);
    const kLine = Math.round(softLine);
    if (isIntegerLine) {
      let pLess = 0;
      for (let k = 0; k < Math.max(0, kLine); k += 1) pLess += negBinPmf(k, mu, r);
      pPush = kLine >= 0 ? negBinPmf(kLine, mu, r) : 0;
      pOver = Math.max(0, 1.0 - pLess - pPush);
      pUnder = pLess;
    } else {
      const kFloor = Math.floor(softLine);
      let pLe = 0;
      for (let k = 0; k <= Math.max(0, kFloor); k += 1) pLe += negBinPmf(k, mu, r);
      pUnder = pLe;
      pOver = Math.max(0, 1.0 - pUnder);
    }
  } else {
    const sigma = CONTINUOUS_SIGMA[statKey] ?? Math.max(3.5, 0.28 * Math.max(1.0, sharpLine));
    const p0 = Math.min(0.92, Math.max(0.08, sharpFairOverAtSharpLine));
    const sScale = sigma / 1.702;
    const muImplied = sharpLine + sScale * Math.log(p0 / (1.0 - p0));
    if (isIntegerLine) {
      const cdfHi = 1.0 / (1.0 + Math.exp(-(softLine + 0.5 - muImplied) / sScale));
      const cdfLo = 1.0 / (1.0 + Math.exp(-(softLine - 0.5 - muImplied) / sScale));
      pPush = Math.max(0, cdfHi - cdfLo);
      pOver = Math.max(0, 1.0 - cdfHi);
      pUnder = Math.max(0, cdfLo);
    } else {
      const cdfL = 1.0 / (1.0 + Math.exp(-(softLine - muImplied) / sScale));
      pOver = Math.max(0, 1.0 - cdfL);
      pUnder = Math.max(0, cdfL);
    }
  }

  const pWin = direction === "OVER" ? pOver : pUnder;
  const pLoss = direction === "OVER" ? pUnder : pOver;
  return {
    pWinCond: pWin / Math.max(1e-9, pWin + pLoss),
    pPush,
  };
}

function americanToImplied(odds: number): number | null {
  if (!Number.isFinite(odds) || odds === 0) return null;
  if (odds < 0) return -odds / (-odds + 100);
  return 100 / (odds + 100);
}

interface SharpPinnaclePropEntry {
  readonly sport: string;
  readonly playerName: string;
  readonly statDisplay: string;
  readonly statKey: string;
  readonly line: number;
  readonly overOdds: number;
  readonly underOdds: number;
  readonly pOverDevig: number;
  readonly pUnderDevig: number;
  readonly matchupId?: number;
  readonly startMs: number;
  readonly ageMinutes: number;
}

const PINNACLE_ARCADIA_LEAGUES: ReadonlyArray<{ readonly sport: string; readonly leagueId: number }> = [
  { sport: "NFL", leagueId: 889 },
  { sport: "NBA", leagueId: 487 },
  { sport: "NHL", leagueId: 1456 },
];

function classifyUpstreamError(err: unknown): string {
  if (err && typeof err === "object" && "name" in err && (err as { name?: unknown }).name === "AbortError") {
    return "timeout";
  }
  if (err && typeof err === "object" && "name" in err && (err as { name?: unknown }).name === "TimeoutError") {
    return "timeout";
  }
  return "err";
}

async function fetchSharpPinnacleArcadiaProps(
  nowMs: number,
  nflScratched: Set<string>,
  nbaScratched: Set<string> = new Set(),
  diagOut?: { statusParts: string[] },
): Promise<Map<string, SharpPinnaclePropEntry>> {
  const map = new Map<string, SharpPinnaclePropEntry>();

  await Promise.allSettled(
    PINNACLE_ARCADIA_LEAGUES.map(async ({ sport, leagueId }) => {
      let muRes: Response;
      let mkRes: Response;
      try {
        [muRes, mkRes] = await Promise.all([
          fetch(`https://guest.api.arcadia.pinnacle.com/0.1/leagues/${leagueId}/matchups`, {
            headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
            signal: AbortSignal.timeout(4500),
          }),
          fetch(`https://guest.api.arcadia.pinnacle.com/0.1/leagues/${leagueId}/markets/straight`, {
            headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
            signal: AbortSignal.timeout(4500),
          }),
        ]);
      } catch (err) {
        diagOut?.statusParts.push(`${sport}:${classifyUpstreamError(err)}`);
        return;
      }
      if (!muRes.ok || !mkRes.ok) {
        diagOut?.statusParts.push(`${sport}:${muRes.status}/${mkRes.status}`);
        return;
      }

      const headerDate = mkRes.headers.get("date") || muRes.headers.get("date");
      const ageMinutes = computeVerifiedAgeMinutes(headerDate, nowMs);
      if (ageMinutes === null) {
        diagOut?.statusParts.push(`${sport}:stale`);
        return;
      }
      diagOut?.statusParts.push(`${sport}:200`);

      const matchups = (await muRes.json()) as Array<{
        id?: number;
        parentId?: number | null;
        startTime?: string;
        special?: { category?: string; description?: string };
        participants?: Array<{ id?: number; name?: string }>;
      }>;
      const markets = (await mkRes.json()) as Array<{
        matchupId?: number;
        key?: string;
        period?: number;
        type?: string;
        isAlternate?: boolean | null;
        cutoffAt?: string;
        prices?: Array<{ participantId?: number; points?: unknown; price?: unknown }>;
      }>;
      if (!Array.isArray(matchups) || !Array.isArray(markets)) return;

      const muById = new Map<number, (typeof matchups)[number]>();
      for (const m of matchups) {
        if (typeof m.id === "number") muById.set(m.id, m);
      }

      const coveredPropIds = new Set<number>();
      for (const mk of markets) {
        if (mk.type === "total" && mk.isAlternate !== true && typeof mk.matchupId === "number") {
          coveredPropIds.add(mk.matchupId);
        }
      }
      const relatedParentIds: number[] = [];
      const seenParents = new Set<number>();
      for (const mu of matchups) {
        if (mu.special?.category !== "Player Props" || typeof mu.id !== "number") continue;
        if (coveredPropIds.has(mu.id)) continue;
        if (typeof mu.parentId !== "number" || seenParents.has(mu.parentId)) continue;
        const parentMu = muById.get(mu.parentId);
        const startIso = parentMu?.startTime || mu.startTime || "";
        const startMs = startIso ? Date.parse(startIso) : Number.NaN;
        if (Number.isFinite(startMs) && startMs <= nowMs) continue;
        seenParents.add(mu.parentId);
        relatedParentIds.push(mu.parentId);
        if (relatedParentIds.length >= 8) break;
      }

      if (relatedParentIds.length > 0) {
        const seenMarketKeys = new Set<string>(
          markets.map((mk) => `${mk.matchupId ?? ""}|${mk.key ?? ""}|${mk.period ?? ""}|${Boolean(mk.isAlternate)}`),
        );
        const relResults = await Promise.allSettled(
          relatedParentIds.map(async (parentId) => {
            const relRes = await fetch(
              `https://guest.api.arcadia.pinnacle.com/0.1/matchups/${parentId}/markets/related/straight`,
              {
                headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
                signal: AbortSignal.timeout(3500),
              },
            );
            if (!relRes.ok) return [];
            const payload = (await relRes.json()) as unknown;
            return Array.isArray(payload) ? (payload as (typeof markets)) : [];
          }),
        );
        for (const r of relResults) {
          if (r.status !== "fulfilled") continue;
          for (const rmk of r.value) {
            const dedupKey = `${rmk.matchupId ?? ""}|${rmk.key ?? ""}|${rmk.period ?? ""}|${Boolean(rmk.isAlternate)}`;
            if (!seenMarketKeys.has(dedupKey)) {
              seenMarketKeys.add(dedupKey);
              markets.push(rmk);
            }
          }
        }
      }

      for (const mk of markets) {
        if (mk.type !== "total" || mk.isAlternate === true || typeof mk.matchupId !== "number") {
          continue;
        }
        const mu = muById.get(mk.matchupId);
        if (!mu || mu.special?.category !== "Player Props") continue;

        const parent = typeof mu.parentId === "number" ? muById.get(mu.parentId) : undefined;
        const startIso = parent?.startTime || mu.startTime || mk.cutoffAt || "";
        const startMs = startIso ? Date.parse(startIso) : Number.NaN;
        if (!Number.isFinite(startMs) || startMs <= nowMs) continue;

        const desc = asciiClean(mu.special.description ?? "");
        const mDesc = desc.match(/^(.+?)\s+Total\s+(.+)$/);
        if (!mDesc) continue;
        const rawPlayer = (mDesc[1] ?? "").replace(/\s*\([A-Z]{2,5}\)\s*$/, "").trim();
        const rawStat = (mDesc[2] ?? "").trim();
        const normPlayer = normalizeName(rawPlayer);
        if (!normPlayer || HARD_SCRATCHED_PLAYERS.has(normPlayer)) continue;
        if (sport === "NFL" && nflScratched.has(normPlayer)) continue;
        if (sport === "NBA" && nbaScratched.has(normPlayer)) continue;

        const statKey = normStat(rawStat, sport);
        if (!statKey || statKey === "anytime_td" || EXCLUDED_CROSSBOOK_STATS.has(statKey)) {
          continue;
        }

        const sideByPartId = new Map<number, "over" | "under">();
        for (const p of mu.participants ?? []) {
          const nmLow = (p.name ?? "").trim().toLowerCase();
          if (typeof p.id === "number" && (nmLow === "over" || nmLow === "under")) {
            sideByPartId.set(p.id, nmLow);
          }
        }

        let overOdds = Number.NaN;
        let underOdds = Number.NaN;
        let overPts = Number.NaN;
        let underPts = Number.NaN;
        for (const pr of mk.prices ?? []) {
          const side = typeof pr.participantId === "number" ? sideByPartId.get(pr.participantId) : undefined;
          const pts = Number(pr.points);
          const price = Number(pr.price);
          if (side === "over" && Number.isFinite(pts) && Number.isFinite(price)) {
            overPts = pts;
            overOdds = price;
          } else if (side === "under" && Number.isFinite(pts) && Number.isFinite(price)) {
            underPts = pts;
            underOdds = price;
          }
        }

        if (
          !Number.isFinite(overOdds) ||
          !Number.isFinite(underOdds) ||
          !Number.isFinite(overPts) ||
          !Number.isFinite(underPts) ||
          Math.abs(overPts - underPts) > 1e-6 ||
          overPts <= 0 ||
          Math.abs(overOdds) < 100 ||
          Math.abs(underOdds) < 100
        ) {
          continue;
        }

        const impOver = americanToImplied(overOdds);
        const impUnder = americanToImplied(underOdds);
        if (impOver === null || impUnder === null || impOver + impUnder <= 0) continue;
        const pOverDevig = impOver / (impOver + impUnder);
        const pUnderDevig = 1 - pOverDevig;

        map.set(`${sport}|${normPlayer}|${statKey}`, {
          sport,
          playerName: rawPlayer,
          statDisplay: rawStat,
          statKey,
          line: overPts,
          overOdds: Math.round(overOdds),
          underOdds: Math.round(underOdds),
          pOverDevig,
          pUnderDevig,
          matchupId: mk.matchupId,
          startMs,
          ageMinutes,
        });
      }
    }),
  );

  return map;
}

interface SoftBookLineEntry {
  readonly book: "PrizePicks" | "Underdog";
  readonly sport: string;
  readonly name: string;
  readonly normPlayer: string;
  readonly team: string;
  readonly statDisplay: string;
  readonly statKey: string;
  readonly line: number;
  readonly startMs: number;
  readonly ageMinutes: number;
  readonly higherMult: number;
  readonly lowerMult: number;
  readonly higherAmerican?: number;
  readonly lowerAmerican?: number;
}

const PRIZEPICKS_LEAGUE_ID_TO_SPORT: Readonly<Record<string, string>> = {
  "9": "NFL",
  "7": "NBA",
  "8": "NHL",
  "15": "CFB",
};

async function fetchSinglePrizePicksMap(
  nowMs: number,
  nflScratched: Set<string>,
  nbaScratched: Set<string> = new Set(),
  diagOut?: { status: string },
): Promise<Map<string, SoftBookLineEntry>> {
  const out = new Map<string, SoftBookLineEntry>();
  try {
    const url = "https://partner-api.prizepicks.com/projections?single_stat=true&per_page=1000";
    const res = await fetch(url, {
      headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
      signal: AbortSignal.timeout(4500),
    });
    if (!res.ok) {
      if (diagOut) diagOut.status = String(res.status);
      return out;
    }
    const headerAge = computeVerifiedAgeMinutes(res.headers.get("date"), nowMs);
    if (headerAge === null) {
      if (diagOut) diagOut.status = "stale";
      return out;
    }
    if (diagOut) diagOut.status = "200";

    const ppJson = (await res.json()) as {
      data?: Array<{
        attributes?: {
          odds_type?: string;
          stat_type?: string;
          line_score?: unknown;
          start_time?: string;
          status?: string;
          is_promo?: boolean;
          flash_sale_line_score?: unknown;
        };
        relationships?: {
          new_player?: { data?: { id?: string } };
          league?: { data?: { id?: string } };
        };
      }>;
      included?: Array<{
        type?: string;
        id?: string;
        attributes?: { display_name?: string; name?: string; team?: string };
      }>;
    };

    const ppPlayers = new Map<string, { name: string; team: string }>();
    for (const inc of ppJson.included ?? []) {
      if (inc.type === "new_player" && inc.id) {
        const name = asciiClean(inc.attributes?.display_name || inc.attributes?.name || "");
        const team = asciiClean(inc.attributes?.team || "").toUpperCase();
        if (name && !name.includes("+") && team) {
          ppPlayers.set(inc.id, { name, team });
        }
      }
    }

    for (const row of ppJson.data ?? []) {
      const leagueId = row.relationships?.league?.data?.id ?? "";
      const sport = PRIZEPICKS_LEAGUE_ID_TO_SPORT[leagueId];
      if (!sport) continue;

      const attrs = row.attributes;
      if (!attrs || (attrs.odds_type && attrs.odds_type !== "standard")) continue;
      if (attrs.is_promo === true || attrs.flash_sale_line_score != null) continue;
      if (attrs.status && attrs.status !== "pre_game") continue;

      const rawStatType = asciiClean(attrs.stat_type ?? "");
      if (!rawStatType || rawStatType.toLowerCase().includes("(combo)")) continue;

      const startMs = attrs.start_time ? Date.parse(attrs.start_time) : Number.NaN;
      if (!Number.isFinite(startMs) || startMs <= nowMs) continue;

      const pid = row.relationships?.new_player?.data?.id;
      const p = pid ? ppPlayers.get(pid) : undefined;
      const line = Number(attrs.line_score);
      if (!p || !p.team || !Number.isFinite(line)) continue;

      const normPlayer = normalizeName(p.name);
      if (!normPlayer || HARD_SCRATCHED_PLAYERS.has(normPlayer)) continue;
      if (sport === "NFL" && nflScratched.has(normPlayer)) continue;
      if (sport === "NBA" && nbaScratched.has(normPlayer)) continue;

      const statKey = normStat(rawStatType, sport);
      if (EXCLUDED_CROSSBOOK_STATS.has(statKey)) continue;
      if (statKey.startsWith("period_") || /^(1h|1q|2h)_/i.test(statKey)) continue;

      const mapKey = `${sport}|${normPlayer}|${statKey}`;
      const prev = out.get(mapKey);
      if (!prev || startMs < prev.startMs) {
        out.set(mapKey, {
          book: "PrizePicks",
          sport,
          name: p.name,
          normPlayer,
          team: p.team,
          statDisplay: rawStatType,
          statKey,
          line,
          startMs,
          ageMinutes: headerAge,
          higherMult: 1.0,
          lowerMult: 1.0,
        });
      }
    }
  } catch (err) {
    if (diagOut) diagOut.status = classifyUpstreamError(err);
    // Gracefully continue with Underdog + Pinnacle Arcadia when PrizePicks is rate-limited
  }
  return out;
}

async function fetchUnderdogMaps(
  nowMs: number,
  nflScratched: Set<string>,
  nbaScratched: Set<string> = new Set(),
  diagOut?: { statusParts: string[] },
): Promise<Map<string, SoftBookLineEntry>> {
  const out = new Map<string, SoftBookLineEntry>();
  const sports = ["NFL", "NBA", "NHL", "CFB"];

  await Promise.allSettled(
    sports.map(async (sport) => {
      let res: Response;
      try {
        res = await fetch(
          `https://api.underdogfantasy.com/v2/over_under_lines?product=fantasy&sport_id=${sport}`,
          {
            headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
            signal: AbortSignal.timeout(4500),
          },
        );
      } catch (err) {
        diagOut?.statusParts.push(`${sport}:${classifyUpstreamError(err)}`);
        return;
      }
      if (!res.ok) {
        diagOut?.statusParts.push(`${sport}:${res.status}`);
        return;
      }
      const headerAge = computeVerifiedAgeMinutes(res.headers.get("date"), nowMs);
      if (headerAge === null) {
        diagOut?.statusParts.push(`${sport}:stale`);
        return;
      }
      diagOut?.statusParts.push(`${sport}:200`);

      const udJson = (await res.json()) as {
        games?: Array<{
          id?: number | string;
          abbreviated_title?: string;
          away_team_id?: string;
          home_team_id?: string;
          scheduled_at?: string;
          status?: string;
        }>;
        appearances?: Array<{
          id?: string;
          player_id?: string;
          match_id?: number | string;
          team_id?: string;
        }>;
        players?: Array<{
          id?: string;
          first_name?: string;
          last_name?: string;
          team_name?: string;
          team?: string;
          team_id?: string;
        }>;
        over_under_lines?: Array<{
          status?: string;
          stat_value?: unknown;
          expires_at?: string;
          over_under?: {
            appearance_stat?: {
              appearance_id?: string;
              stat?: string;
              display_stat?: string;
            };
          };
          options?: Array<{
            choice?: string;
            payout_multiplier?: unknown;
            decimal_price?: unknown;
            american_price?: unknown;
          }>;
        }>;
      };

      const teamIdToAbbr = new Map<string, string>();
      const matchIdToStartMs = new Map<string, number>();
      for (const g of udJson.games ?? []) {
        const schedMs = g.scheduled_at ? Date.parse(g.scheduled_at) : Number.NaN;
        if (g.id != null && Number.isFinite(schedMs)) {
          matchIdToStartMs.set(String(g.id), schedMs);
        }
        const parts = (g.abbreviated_title || "").split("@").map((s) => asciiClean(s).toUpperCase());
        if (parts.length === 2 && parts[0] && parts[1]) {
          if (g.away_team_id) teamIdToAbbr.set(g.away_team_id, parts[0]);
          if (g.home_team_id) teamIdToAbbr.set(g.home_team_id, parts[1]);
        }
      }

      const appMap = new Map<string, { playerId: string; startMs: number; teamAbbr: string }>();
      for (const a of udJson.appearances ?? []) {
        if (!a.id || !a.player_id) continue;
        const startMs =
          a.match_id != null && matchIdToStartMs.has(String(a.match_id))
            ? matchIdToStartMs.get(String(a.match_id))!
            : Number.NaN;
        const teamAbbr = a.team_id ? teamIdToAbbr.get(a.team_id) ?? "" : "";
        appMap.set(a.id, { playerId: a.player_id, startMs, teamAbbr });
      }

      const udPlayers = new Map<string, { name: string; team: string }>();
      for (const pl of udJson.players ?? []) {
        if (!pl.id) continue;
        const resolvedTeam = asciiClean(
          pl.team_name || pl.team || (pl.team_id ? teamIdToAbbr.get(pl.team_id) : "") || "",
        ).toUpperCase();
        udPlayers.set(pl.id, {
          name: asciiClean(`${pl.first_name ?? ""} ${pl.last_name ?? ""}`),
          team: resolvedTeam,
        });
      }

      for (const item of udJson.over_under_lines ?? []) {
        if (item.status !== "active") continue;
        const opts = item.options ?? [];
        if (opts.length < 2) continue;
        let higherMult = Number.NaN;
        let lowerMult = Number.NaN;
        let higherAmerican: number | undefined;
        let lowerAmerican: number | undefined;
        for (const opt of opts) {
          let mult = Number.NaN;
          if (opt.payout_multiplier != null && String(opt.payout_multiplier).trim() !== "") {
            mult = Number(opt.payout_multiplier);
          } else if (opt.decimal_price != null && String(opt.decimal_price).trim() !== "") {
            const decVal = Number(opt.decimal_price);
            if (Number.isFinite(decVal)) {
              if (decVal >= 0.85 && decVal <= 1.25) mult = decVal;
              else if (decVal >= 1.75 && decVal <= 2.08) mult = 1.0;
            }
          }
          let amVal: number | undefined;
          if (opt.american_price != null && String(opt.american_price).trim() !== "") {
            const amNum = Number(opt.american_price);
            if (Number.isFinite(amNum) && Math.abs(amNum) >= 100) {
              amVal = Math.round(amNum);
            }
          }
          const choiceLow = (opt.choice || "").trim().toLowerCase();
          if (choiceLow === "higher" || choiceLow === "over" || choiceLow === "more") {
            higherMult = mult;
            higherAmerican = amVal;
          } else if (choiceLow === "lower" || choiceLow === "under" || choiceLow === "fewer") {
            lowerMult = mult;
            lowerAmerican = amVal;
          }
        }
        if (
          !Number.isFinite(higherMult) ||
          !Number.isFinite(lowerMult) ||
          higherMult < 0.85 ||
          higherMult > 1.25 ||
          lowerMult < 0.85 ||
          lowerMult > 1.25
        ) {
          continue;
        }

        const line = Number(item.stat_value);
        const stat = item.over_under?.appearance_stat;
        const app = stat?.appearance_id ? appMap.get(stat.appearance_id) : undefined;
        const p = app ? udPlayers.get(app.playerId) : undefined;
        const rawStat = asciiClean(stat?.stat || stat?.display_stat || "");
        if (!p || !rawStat || !Number.isFinite(line)) continue;
        if (rawStat.toLowerCase().startsWith("period_")) continue;

        const resolvedTeam = p.team || app?.teamAbbr || "";
        if (!resolvedTeam) continue;

        const startMs = item.expires_at
          ? Date.parse(item.expires_at)
          : (app?.startMs ?? Number.NaN);
        if (!Number.isFinite(startMs) || startMs <= nowMs) continue;

        const normPlayer = normalizeName(p.name);
        if (!normPlayer || HARD_SCRATCHED_PLAYERS.has(normPlayer)) continue;
        if (sport === "NFL" && nflScratched.has(normPlayer)) continue;
        if (sport === "NBA" && nbaScratched.has(normPlayer)) continue;

        const statKey = normStat(rawStat, sport);
        if (EXCLUDED_CROSSBOOK_STATS.has(statKey)) continue;

        const mapKey = `${sport}|${normPlayer}|${statKey}`;
        const prev = out.get(mapKey);
        const prevSkew = prev
          ? Math.abs(prev.higherMult - 1.0) + Math.abs(prev.lowerMult - 1.0)
          : Number.POSITIVE_INFINITY;
        const nextSkew = Math.abs(higherMult - 1.0) + Math.abs(lowerMult - 1.0);
        if (!prev || nextSkew < prevSkew - 1e-6) {
          out.set(mapKey, {
            book: "Underdog",
            sport,
            name: p.name,
            normPlayer,
            team: resolvedTeam,
            statDisplay: asciiClean(stat?.display_stat || rawStat),
            statKey,
            line,
            startMs,
            ageMinutes: headerAge,
            higherMult,
            lowerMult,
            higherAmerican,
            lowerAmerican,
          });
        }
      }
    }),
  );

  return out;
}

function evaluateSharpVsSoftEdge(
  soft: SoftBookLineEntry,
  sharp: SharpPinnaclePropEntry,
  compareBook: "Pinnacle" | "Underdog" = "Pinnacle",
): EvOpportunityRow | null {
  if (!soft.team || !Number.isFinite(soft.line) || !Number.isFinite(sharp.line)) {
    return null;
  }
  const ageMinutes = Math.round(Math.max(soft.ageMinutes, sharp.ageMinutes) * 10) / 10;
  if (!Number.isFinite(ageMinutes) || ageMinutes < 0 || ageMinutes >= MAX_SNAPSHOT_AGE_MINUTES) {
    return null;
  }

  const gap = Math.abs(sharp.line - soft.line);
  const isInt = Math.abs(soft.line - Math.round(soft.line)) < 1e-6;
  const isUnderdog = soft.book === "Underdog";

  let best:
    | {
        direction: "OVER" | "UNDER";
        fairProb: number;
        adj5FlexRoi: number;
        adj6FlexRoi: number;
        bestRoi: number;
      }
    | null = null;

  for (const candDir of ["OVER", "UNDER"] as const) {
    const mult = isUnderdog
      ? candDir === "OVER"
        ? soft.higherMult
        : soft.lowerMult
      : 1.0;
    if (!Number.isFinite(mult) || mult < 0.85 || mult > 1.25) {
      continue;
    }

    const sharpDirProb = candDir === "OVER" ? sharp.pOverDevig : sharp.pUnderDevig;
    let candFairProb: number;
    let candPPush = 0.0;

    if (gap < 1e-6) {
      candFairProb = Math.min(0.68, sharpDirProb);
      if (isInt) {
        candPPush = computeScaleAwareConditionalWinProb(
          soft.statKey,
          soft.line,
          sharp.line,
          candDir,
          sharp.pOverDevig,
          soft.sport,
        ).pPush;
      }
    } else {
      if (isInt && gap <= 0.5 && sharpDirProb < 0.485) {
        continue;
      }
      const scaleEst = computeScaleAwareConditionalWinProb(
        soft.statKey,
        soft.line,
        sharp.line,
        candDir,
        sharp.pOverDevig,
        soft.sport,
      );
      const favorableGap =
        (candDir === "OVER" && soft.line < sharp.line) ||
        (candDir === "UNDER" && soft.line > sharp.line);
      candFairProb = favorableGap
        ? Math.min(0.68, Math.max(sharpDirProb, scaleEst.pWinCond))
        : Math.min(0.68, scaleEst.pWinCond);
      candPPush = scaleEst.pPush;
    }

    const adj5FlexRoi = computeHomogeneousFlexSlipRoiPct(5, candFairProb, candPPush, 0.01, mult);
    const adj6FlexRoi = computeHomogeneousFlexSlipRoiPct(6, candFairProb, candPPush, 0.01, mult);
    const bestRoi = Math.max(adj5FlexRoi, adj6FlexRoi);
    if (bestRoi < MIN_EV_5FLEX_PCT) {
      continue;
    }

    if (
      !best ||
      bestRoi > best.bestRoi + 1e-9 ||
      (Math.abs(bestRoi - best.bestRoi) <= 1e-9 && candFairProb > best.fairProb)
    ) {
      best = {
        direction: candDir,
        fairProb: candFairProb,
        adj5FlexRoi,
        adj6FlexRoi,
        bestRoi,
      };
    }
  }

  if (!best) return null;

  const slugPlayer = soft.normPlayer.replace(/\s+/g, "_");
  return {
    id: `sharp_${soft.sport}_${soft.book.toLowerCase()}_${slugPlayer}_${soft.statKey}`,
    edge_type: "SHARP_VS_SOFT",
    sport: soft.sport,
    book: soft.book,
    compare_book: compareBook,
    player_name: soft.name,
    team: soft.team,
    stat_display: soft.statDisplay || sharp.statDisplay,
    stat_key: soft.statKey,
    direction: best.direction,
    line: soft.line,
    soft_line: soft.line,
    sharp_line: sharp.line,
    line_gap: Math.round(gap * 100) / 100,
    pinnacle_over_odds: sharp.overOdds,
    pinnacle_under_odds: sharp.underOdds,
    pinnacle_matchup_id: sharp.matchupId,
    fair_prob: Math.round(best.fairProb * 10000) / 10000,
    conviction_score: Math.min(78, Math.max(56, Math.round(best.fairProb * 100))),
    ev_5flex_pct: Math.round(best.adj5FlexRoi * 100) / 100,
    ev_6flex_pct: Math.round(best.adj6FlexRoi * 100) / 100,
    kelly_units: Math.round(Math.min(1.25, Math.max(0.25, best.bestRoi * 0.08)) * 100) / 100,
    snapshot_age_minutes: ageMinutes,
    start_time: new Date(soft.startMs).toISOString(),
  };
}

export async function fetchLiveCrossBookBoard(
  nbaScratchedArg?: Set<string>,
): Promise<EvBoardPayload> {
  const startedMs = Date.now();
  const nowMs = startedMs;
  const nflScratched = loadStage0NflScratchedSet();
  const explicitNbaScratched = nbaScratchedArg !== undefined;
  const rawNbaScratched = nbaScratchedArg ?? loadStage0NbaScratchedSet();
  const fetchNbaScratch = explicitNbaScratched ? rawNbaScratched : new Set<string>();
  const pinDiag = { statusParts: [] as string[] };
  const ppDiag = { status: "unknown" };
  const udDiag = { statusParts: [] as string[] };

  const [sharpPinnacleMap, ppMap, udMap] = await Promise.all([
    fetchSharpPinnacleArcadiaProps(nowMs, nflScratched, fetchNbaScratch, pinDiag),
    fetchSinglePrizePicksMap(nowMs, nflScratched, fetchNbaScratch, ppDiag),
    fetchUnderdogMaps(nowMs, nflScratched, fetchNbaScratch, udDiag),
  ]);

  const activePinnacleNbaPlayers = new Set<string>();
  for (const sharpEntry of sharpPinnacleMap.values()) {
    if (sharpEntry.sport === "NBA") {
      const np = normalizeName(sharpEntry.playerName);
      if (np) activePinnacleNbaPlayers.add(np);
    }
  }
  const nbaScratched = explicitNbaScratched
    ? rawNbaScratched
    : new Set([...rawNbaScratched].filter((p) => !activePinnacleNbaPlayers.has(p)));

  const hasPinnacleCfb = [...sharpPinnacleMap.values()].some((s) => s.sport === "CFB");
  const cfbUdConsensus = new Map<string, SharpPinnaclePropEntry>();
  if (!hasPinnacleCfb) {
    for (const [mapKey, udEntry] of udMap.entries()) {
      if (
        udEntry.sport !== "CFB" ||
        udEntry.higherAmerican === undefined ||
        udEntry.lowerAmerican === undefined
      ) {
        continue;
      }
      const impOver = americanToImplied(udEntry.higherAmerican);
      const impUnder = americanToImplied(udEntry.lowerAmerican);
      if (impOver === null || impUnder === null || impOver + impUnder <= 0) continue;
      const pOverDevig = impOver / (impOver + impUnder);
      cfbUdConsensus.set(mapKey, {
        sport: "CFB",
        playerName: udEntry.name,
        statDisplay: udEntry.statDisplay,
        statKey: udEntry.statKey,
        line: udEntry.line,
        overOdds: udEntry.higherAmerican,
        underOdds: udEntry.lowerAmerican,
        pOverDevig,
        pUnderDevig: 1 - pOverDevig,
        startMs: udEntry.startMs,
        ageMinutes: udEntry.ageMinutes,
      });
    }
  }

  const edgesBySlot = new Map<string, EvOpportunityRow>();

  for (const soft of [...ppMap.values(), ...udMap.values()]) {
    if (!explicitNbaScratched && soft.sport === "NBA" && nbaScratched.has(soft.normPlayer)) {
      continue;
    }
    const mapKey = `${soft.sport}|${soft.normPlayer}|${soft.statKey}`;
    let sharp = sharpPinnacleMap.get(mapKey);
    let compareBook: "Pinnacle" | "Underdog" = "Pinnacle";
    if (!sharp && soft.sport === "CFB") {
      sharp = cfbUdConsensus.get(mapKey);
      if (sharp) compareBook = "Underdog";
    }
    if (!sharp) continue;
    if (Math.abs(soft.startMs - sharp.startMs) > 14 * 3600 * 1000) {
      continue;
    }
    const candidate = evaluateSharpVsSoftEdge(soft, sharp, compareBook);
    if (candidate) {
      const slotKey = `${candidate.sport}|${candidate.book}|${soft.normPlayer}|${soft.statKey}`;
      edgesBySlot.set(slotKey, candidate);
    }
  }

  const allSortedEdges = [...edgesBySlot.values()].sort(
    (a, b) => Math.max(b.ev_5flex_pct, b.ev_6flex_pct) - Math.max(a.ev_5flex_pct, a.ev_6flex_pct),
  );
  const edges = allSortedEdges.slice(0, 80);
  const correlatedSlips = buildCorrelatedSlips(allSortedEdges, 8, nbaScratched);

  const bySport: Record<string, number> = { NFL: 0, NBA: 0, NHL: 0, CFB: 0 };
  for (const edge of edges) {
    bySport[edge.sport] = (bySport[edge.sport] ?? 0) + 1;
  }

  const udSportOrder: Record<string, number> = { NBA: 0, NFL: 1, NHL: 2, CFB: 3 };
  const sortedUdParts = [...udDiag.statusParts].sort((a, b) => {
    const spA = a.split(":")[0] ?? "";
    const spB = b.split(":")[0] ?? "";
    const ordA = udSportOrder[spA] ?? 99;
    const ordB = udSportOrder[spB] ?? 99;
    if (ordA !== ordB) return ordA - ordB;
    return a.localeCompare(b);
  });

  return {
    generated_at: new Date().toISOString(),
    counts: {
      total_edges: edges.length,
      sharp_vs_soft: edges.length,
      cross_book_gaps: 0,
      correlated_slips: correlatedSlips.length,
      by_sport: bySport,
    },
    edges,
    correlated_slips: correlatedSlips,
    diagnostics: {
      pinnacleProps: sharpPinnacleMap.size,
      prizepicksProps: ppMap.size,
      underdogProps: udMap.size,
      pinnacleStatus: pinDiag.statusParts.sort().join(",") || "none",
      prizepicksStatus: ppDiag.status,
      underdogStatus: sortedUdParts.join(",") || "none",
      elapsedMs: Math.max(0, Date.now() - startedMs),
    },
  };
}

function enrichBoardWithCorrelatedSlips(
  payload: EvBoardPayload,
  nbaScratched: Set<string> = new Set(),
): EvBoardPayload {
  if (payload.correlated_slips.length > 0 || payload.edges.length === 0) {
    return payload;
  }
  const correlatedSlips = buildCorrelatedSlips(payload.edges, 8, nbaScratched);
  return {
    ...payload,
    counts: {
      ...payload.counts,
      correlated_slips: correlatedSlips.length,
    },
    correlated_slips: correlatedSlips,
  };
}

export async function readNeonEvBoardSnapshot(
  now: number = Date.now(),
  nbaScratched: Set<string> = new Set(),
): Promise<EvBoardPayload | null> {
  if (isNeonSleepWindow(new Date(now)) || isStubMode()) {
    return null;
  }
  try {
    const packet = (await db.nbaSealedSlatePacket.findUnique({
      where: { id: NEON_EV_PACKET_ID },
    })) as {
      windowSlot?: string | null;
      sealedAt?: Date | string | null;
      payloadJson?: unknown;
    } | null;
    if (!packet || !packet.payloadJson) {
      return null;
    }
    if (
      typeof packet.windowSlot === "string" &&
      packet.windowSlot.trim().length > 0 &&
      !EV_BOARD_WINDOW_SLOTS.has(packet.windowSlot.trim())
    ) {
      return null;
    }
    const rawPayload =
      typeof packet.payloadJson === "string"
        ? (JSON.parse(packet.payloadJson) as EvBoardPayload)
        : (packet.payloadJson as unknown as EvBoardPayload);
    if (!rawPayload || !Array.isArray(rawPayload.edges)) {
      return null;
    }

    const sealedMs =
      packet.sealedAt instanceof Date
        ? packet.sealedAt.getTime()
        : Date.parse(String(packet.sealedAt ?? ""));
    const generatedMs = rawPayload.generated_at ? Date.parse(rawPayload.generated_at) : Number.NaN;
    const refMs = Number.isFinite(generatedMs) ? generatedMs : sealedMs;
    if (!Number.isFinite(refMs)) {
      return null;
    }
    const ageMin = (now - refMs) / 60_000;
    if (ageMin < -5 || ageMin >= NEON_SNAPSHOT_MAX_AGE_MINUTES) {
      return null;
    }

    const nflScratched = loadStage0NflScratchedSet();
    const cleanEdges = rawPayload.edges.filter((e) => {
      if (!isStartTimeFutureOrUnset(e.start_time, now)) return false;
      const normPlayer = normalizeName(e.player_name);
      if (!normPlayer || HARD_SCRATCHED_PLAYERS.has(normPlayer)) return false;
      if (e.sport.toUpperCase() === "NFL" && nflScratched.has(normPlayer)) return false;
      if (e.sport.toUpperCase() === "NBA" && nbaScratched.has(normPlayer)) return false;
      return true;
    });

    const correlatedSlips = buildCorrelatedSlips(cleanEdges, 8, nbaScratched);
    const bySport: Record<string, number> = { NFL: 0, NBA: 0, NHL: 0, CFB: 0 };
    for (const edge of cleanEdges) {
      bySport[edge.sport] = (bySport[edge.sport] ?? 0) + 1;
    }

    return {
      ...rawPayload,
      source: "neon_live",
      counts: {
        ...rawPayload.counts,
        total_edges: cleanEdges.length,
        sharp_vs_soft: cleanEdges.filter((e) => e.edge_type === "SHARP_VS_SOFT").length,
        cross_book_gaps: cleanEdges.filter((e) => e.edge_type === "CROSS_BOOK_LINE_GAP").length,
        correlated_slips: correlatedSlips.length,
        by_sport: bySport,
      },
      edges: cleanEdges,
      correlated_slips: correlatedSlips,
    };
  } catch {
    return null;
  }
}

export async function loadEvBoard(nbaScratchedArg?: Set<string>): Promise<EvBoardPayload> {
  const now = Date.now();
  const nflScratched = loadStage0NflScratchedSet();
  const nbaScratched = nbaScratchedArg ?? loadStage0NbaScratchedSet();
  if (cachedBoard && cachedBoard.expiresAt > now) {
    const cleanCachedEdges = cachedBoard.payload.edges.filter(
      (e) =>
        isStartTimeFutureOrUnset(e.start_time, now) &&
        !(e.sport.toUpperCase() === "NBA" && nbaScratched.has(normalizeName(e.player_name))),
    );
    if (cleanCachedEdges.length === cachedBoard.payload.edges.length) {
      return cachedBoard.payload;
    }
    const cleanCachedSlips = buildCorrelatedSlips(cleanCachedEdges, 8, nbaScratched);
    const bySport: Record<string, number> = { NFL: 0, NBA: 0, NHL: 0, CFB: 0 };
    for (const edge of cleanCachedEdges) {
      bySport[edge.sport] = (bySport[edge.sport] ?? 0) + 1;
    }
    return {
      ...cachedBoard.payload,
      counts: {
        ...cachedBoard.payload.counts,
        total_edges: cleanCachedEdges.length,
        sharp_vs_soft: cleanCachedEdges.length,
        correlated_slips: cleanCachedSlips.length,
        by_sport: bySport,
      },
      edges: cleanCachedEdges,
      correlated_slips: cleanCachedSlips,
    };
  }

  const neonSnapshot = await readNeonEvBoardSnapshot(now, nbaScratched);
  if (neonSnapshot) {
    cachedBoard = { expiresAt: now + MEMORY_CACHE_TTL_MS, payload: neonSnapshot };
    return neonSnapshot;
  }

  const disk = readDiskEvBoard(now, nflScratched, nbaScratched);
  const recentGoodLive =
    lastGoodLiveBoard && now - lastGoodLiveBoard.capturedAt < LAST_GOOD_LIVE_TTL_MS
      ? ({ ...lastGoodLiveBoard.payload, source: "live_cached" as const })
      : null;
  const diskFallback =
    disk && disk.edges.length > 0
      ? { ...enrichBoardWithCorrelatedSlips(disk, nbaScratched), source: "disk_fallback" as const }
      : null;
  const fallbackPayload = recentGoodLive ?? diskFallback;

  const livePromise = fetchLiveCrossBookBoard(nbaScratched).catch(() => null);
  const payload = await Promise.race([
    livePromise.then((live) => {
      if (live && live.edges.length > 0) {
        const tagged = { ...live, source: "live" as const };
        lastGoodLiveBoard = { capturedAt: Date.now(), payload: tagged };
        return tagged;
      }
      return (
        fallbackPayload ??
        live ?? {
          generated_at: new Date().toISOString(),
          source: "live" as const,
          counts: {
            total_edges: 0,
            sharp_vs_soft: 0,
            cross_book_gaps: 0,
            correlated_slips: 0,
            by_sport: { NFL: 0, NBA: 0, NHL: 0, CFB: 0 },
          },
          edges: [],
          correlated_slips: [],
        }
      );
    }),
    new Promise<EvBoardPayload | null>((resolve) =>
      setTimeout(() => resolve(fallbackPayload), 5500),
    ),
  ]).then(async (fast) => {
    if (fast) return fast;
    const live = await livePromise;
    if (live && live.edges.length > 0) {
      const tagged = { ...live, source: "live" as const };
      lastGoodLiveBoard = { capturedAt: Date.now(), payload: tagged };
      return tagged;
    }
    return (
      fallbackPayload ??
      live ?? {
        generated_at: new Date().toISOString(),
        source: "live" as const,
        counts: {
          total_edges: 0,
          sharp_vs_soft: 0,
          cross_book_gaps: 0,
          correlated_slips: 0,
          by_sport: { NFL: 0, NBA: 0, NHL: 0, CFB: 0 },
        },
        edges: [],
        correlated_slips: [],
      }
    );
  });
  void livePromise.then((live) => {
    if (live && live.edges.length > 0) {
      const tagged = { ...live, source: "live" as const };
      lastGoodLiveBoard = { capturedAt: Date.now(), payload: tagged };
      cachedBoard = { expiresAt: Date.now() + MEMORY_CACHE_TTL_MS, payload: tagged };
    }
  });
  cachedBoard = { expiresAt: now + MEMORY_CACHE_TTL_MS, payload };
  return payload;
}

const VALID_EV_SPORTS = new Set(["NFL", "NBA", "NHL", "CFB"]);

export async function GET(request?: Request): Promise<NextResponse> {
  let requestedSport = "ALL";
  let useSortCache = false;
  if (request?.url) {
    try {
      const parsedUrl = new URL(request.url);
      const rawSport = parsedUrl.searchParams.get("sport");
      if (rawSport) {
        const upper = rawSport.trim().toUpperCase();
        if (VALID_EV_SPORTS.has(upper)) {
          requestedSport = upper;
        }
      }
      useSortCache = parsedUrl.searchParams.get("sortCache") === "1";
    } catch {
      // Ignore malformed URL and default to ALL
    }
  }

  const nbaScratched = loadStage0NbaScratchedSet();
  const [board, viewer] = await Promise.all([loadEvBoard(nbaScratched), getViewerEntitlements()]);
  const isPro = Boolean(viewer.canSeePremiumPicks || viewer.canUseFantasyFull);
  const nowMs = Date.now();
  const cleanEdges = board.edges.filter(
    (e) =>
      isStartTimeFutureOrUnset(e.start_time, nowMs) &&
      !(e.sport.toUpperCase() === "NBA" && nbaScratched.has(normalizeName(e.player_name))),
  );
  const cleanSlips = buildCorrelatedSlips(cleanEdges, 8, nbaScratched);
  const bySport: Record<string, number> = { NFL: 0, NBA: 0, NHL: 0, CFB: 0 };
  for (const edge of cleanEdges) {
    bySport[edge.sport] = (bySport[edge.sport] ?? 0) + 1;
  }

  const scopedEdges =
    requestedSport === "ALL"
      ? cleanEdges
      : cleanEdges.filter((e) => e.sport.toUpperCase() === requestedSport);
  const scopedSlips =
    requestedSport === "ALL"
      ? cleanSlips
      : cleanSlips.filter((s) => s.sport.toUpperCase() === requestedSport);

  let leaderboardBackend = "skipped";
  if (scopedEdges.length > 0) {
    try {
      const entries = scopedEdges.map((edge) => ({
        memberId: edge.id,
        score: Number((edge.ev_5flex_pct + edge.conviction_score * 0.001).toFixed(4)),
        payload: edge,
      }));
      const upsertRes = await Promise.race([
        upsertSortedLeaderboard({
          board: "ev",
          sport: requestedSport,
          scope: "live",
          entries,
        }),
        new Promise<null>((resolve) => setTimeout(() => resolve(null), 600)),
      ]);
      if (upsertRes) {
        leaderboardBackend = upsertRes.backend;
      }
      if (useSortCache) {
        const cached = await Promise.race([
          queryTopLeaderboard<EvOpportunityRow>({
            board: "ev",
            sport: requestedSport,
            scope: "live",
            limit: Math.min(200, scopedEdges.length),
          }),
          new Promise<null>((resolve) => setTimeout(() => resolve(null), 400)),
        ]);
        if (cached) {
          leaderboardBackend = cached.backend;
        }
      }
    } catch {
      leaderboardBackend = "error_skipped";
    }
  }

  const counts = {
    ...board.counts,
    total_edges: scopedEdges.length,
    sharp_vs_soft: scopedEdges.length,
    correlated_slips: scopedSlips.length,
    by_sport: bySport,
  };
  const edges = isPro
    ? scopedEdges
    : selectUniquePlayerProps(scopedEdges, (e) => e.player_name, FREE_PROPS_PREVIEW_LIMIT);
  const correlatedSlips = isPro ? scopedSlips : [];
  const diag = board.diagnostics;
  const upstreamCountsHeader = diag
    ? `pin=${diag.pinnacleProps};pp=${diag.prizepicksProps};ud=${diag.underdogProps}`
    : `source=${board.source ?? "cached_or_disk"}`;
  const upstreamStatusHeader = diag
    ? `pin=${diag.pinnacleStatus};pp=${diag.prizepicksStatus};ud=${diag.underdogStatus};ms=${diag.elapsedMs}`
    : `source=${board.source ?? "cached_or_disk"}`;

  return NextResponse.json(
    {
      unlocked: isPro,
      source: board.source ?? "live",
      generatedAt: board.generated_at,
      counts,
      edges,
      correlatedSlips,
      hiddenCount: Math.max(0, scopedEdges.length - edges.length),
    },
    {
      status: 200,
      headers: {
        "Cache-Control": "no-store, max-age=0",
        "X-EV-Upstream-Counts": upstreamCountsHeader,
        "X-EV-Upstream-Status": upstreamStatusHeader,
        "X-GSE-Leaderboard-Backend": leaderboardBackend,
      },
    },
  );
}
