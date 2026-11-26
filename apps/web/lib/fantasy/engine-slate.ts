/**
 * Engine-backed DFS slate provider — kills the sample-slate fallback.
 *
 * THE GAP THIS CLOSES. `registerDfsSlateProvider` had ZERO production callers
 * (verified: `git grep registerDfsSlateProvider apps/web` returns only
 * `dfs.test.ts` and its own definition), so `activeDfsSlate()` — the default
 * argument to `optimizeExact`, `kBest`, `optimizeDiverse` and
 * `optimizeExactLineup` in `lib/fantasy/dfs-exact.ts` — always returned
 * `ILLUSTRATIVE_DFS`, whose own header says "Fictional players, real team
 * codes, illustrative numbers." The best optimizer in the repo was optimizing
 * a fiction.
 *
 * This provider projects from the tables the platform ALREADY populates:
 *   - `player_game_stats.fantasyPointsPpr` (35,168 rows measured on prod)
 *   - `injuries` (6,501) and `depth_chart_entries` (2,242) through the
 *     adjustment layer (TSW-1)
 * and registers itself as the live provider.
 *
 * WHAT IT WILL NOT DO, and these are the rules that make it usable at all:
 *   - It never invents a player. A player with no measured recent form does
 *     not appear; an absent slate is an empty slate, not a sample slate.
 *   - `proj` is a MEASURED points-per-game average with a stated window, not a
 *     model output. `floor`/`ceiling` are the observed min/max in the SAME
 *     window, so they cannot claim a range the data never produced.
 *   - `own` (projected field ownership) is NOT derivable from anything in the
 *     repo. It is left `null`-equivalent (0.5, the neutral) and flagged, rather
 *     than guessed — the tournament edge depends on it, so a wrong value is
 *     worse than an honest one. See `ownershipIsAssumed` in the report.
 *   - `salary` is not a projection at all. With no licensed DK salary feed the
 *     provider reports `salary: 0` and sets `salaryIsReal: false`; the
 *     optimizer's cap is then a no-op rather than a silent constraint. A
 *     licensed feed drops in via `salaryByPlayerId`.
 *
 * Db-injected, read-only, and no wall clock in the projection math (`now` is a
 * parameter) so a slate is replayable.
 */

import { db } from "@sports/db";
import { registerDfsSlateProvider, type DfsSlateProvider } from "@/lib/integrations/dfs";
import type { DfsPlayer, DfsPos } from "@/lib/fantasy/dfs-slate";
import {
  applyFantasyAdjustment,
  adjustmentsMayMovePublished,
  computeAdjustments,
  rollUpByPlayer,
  parsePosition,
  type InjuryContext,
  type PlayerContext,
} from "@/lib/signals/adjustment-layer";

/** How many recent games form a player's projection window. */
export const PROJECTION_WINDOW = 5;

/**
 * Position mapping. ONLY the four DFS skill positions are mapped. Kickers and
 * punters used to be mapped to "DST" — that dressed a kicker up as a team
 * defense, which is an invented player at a position he does not play. A
 * position we cannot map is dropped, never coerced.
 */
const POS_TO_DFS: Readonly<Record<string, DfsPos>> = {
  QB: "QB", RB: "RB", WR: "WR", TE: "TE",
};

export interface EngineSlateOptions {
  readonly season: number;
  readonly week: number;
  /** Injected clock. Never `new Date()` inside the projection. */
  readonly now: string;
  /** Licensed salary feed, when one exists. Absent = salaryIsReal false. */
  readonly salaryByPlayerId?: Readonly<Record<string, number>>;
  /** Live DraftKings salary feed keyed by normalized player name. */
  readonly salaryByPlayerName?: Readonly<Record<string, number>>;
  /** Optional DraftKings draftGroupId to fetch live public salary CSV. */
  readonly draftGroupId?: string;
  /** Injected fetch for deterministic tests without live network. */
  readonly fetchImpl?: typeof fetch;
  /** Measured adjustment magnitudes; absent = adjustments stay uncalibrated. */
  readonly magnitudes?: Readonly<Record<string, number>>;
  /** Minimum games in the window for a player to be projectable at all. */
  readonly minGames?: number;
  /**
   * Team abbreviations actually on the slate being priced. When supplied, a
   * player whose team is not on it is dropped — the board is the games being
   * played, not the whole season's stat table.
   */
  readonly teams?: readonly string[];
  /** Team abbreviation → this slate's opponent abbreviation (from the games table). */
  readonly opponentByTeam?: Readonly<Record<string, string>>;
  /**
   * playerId → team abbreviation. The `player_game_stats.team` column and
   * `players.recentTeam` are both NULL for the current season cohort, so the
   * live depth chart is the only real team association on the row.
   */
  readonly teamByPlayerId?: Readonly<Record<string, string>>;
}

export interface EngineSlateReport {
  readonly players: readonly DfsPlayer[];
  /** Players dropped for insufficient measured history, and why. */
  readonly dropped: readonly { playerId: string; name: string; games: number; reason: string }[];
  readonly adjustmentCount: number;
  /** True when a measured magnitude was supplied for the adjustments used. */
  readonly adjustmentsCalibrated: boolean;
  /** FALSE until a licensed salary feed is wired. Optimizer cap is a no-op. */
  readonly salaryIsReal: boolean;
  /** TRUE: field ownership is the neutral 0.5, NOT a projection. */
  readonly ownershipIsAssumed: boolean;
  readonly window: number;
  readonly season: number;
  readonly week: number;
}

const NEUTRAL_OWNERSHIP = 0.5;
const DK_AVAILABLE_PLAYERS_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv";

export function normalizePlayerNameKey(name: string): string {
  return name
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ")
    .split(/\s+/)
    .filter((tok) => tok.length > 0 && !new Set(["jr", "sr", "ii", "iii", "iv", "v"]).has(tok))
    .join("");
}

function splitCsvLine(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i += 1) {
    const ch = line[i]!;
    if (ch === '"') {
      inQuotes = !inQuotes;
    } else if (ch === "," && !inQuotes) {
      out.push(cur.trim());
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur.trim());
  return out;
}

export function parseDraftKingsSalaryCsv(csvText: string): {
  readonly byName: Record<string, number>;
  readonly byId: Record<string, number>;
} {
  const lines = csvText.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) return { byName: {}, byId: {} };
  const headers = splitCsvLine(lines[0]!.replace(/^\uFEFF/, "")).map((h) => h.toLowerCase());
  const nameIdx = headers.findIndex((h) => h === "name");
  const idIdx = headers.findIndex((h) => h === "id");
  const salIdx = headers.findIndex((h) => h === "salary");
  const rosterPosIdx = headers.findIndex((h) => h === "roster position");
  if (nameIdx < 0 || salIdx < 0) return { byName: {}, byId: {} };

  const byName: Record<string, number> = {};
  const byId: Record<string, number> = {};
  const hasBaseSalaryForName = new Set<string>();
  for (let i = 1; i < lines.length; i += 1) {
    const cols = splitCsvLine(lines[i]!);
    const rawName = cols[nameIdx] ?? "";
    const rawId = idIdx >= 0 ? (cols[idIdx] ?? "") : "";
    const rosterPos = rosterPosIdx >= 0 ? (cols[rosterPosIdx] ?? "").trim().toUpperCase() : "";
    const sal = Number(cols[salIdx] ?? "0");
    if (!rawName || !Number.isFinite(sal) || sal <= 0) continue;
    const nk = normalizePlayerNameKey(rawName);
    if (nk) {
      if (rosterPos === "CPT") {
        if (!hasBaseSalaryForName.has(nk)) {
          byName[nk] = Math.round(sal / 1.5);
        }
      } else {
        byName[nk] = sal;
        hasBaseSalaryForName.add(nk);
      }
    }
    if (rawId) byId[rawId] = sal;
  }
  return { byName, byId };
}

export async function fetchLiveDraftKingsSalaryMap(
  draftGroupId: string,
  fetchImpl?: typeof fetch,
): Promise<{ readonly byName: Record<string, number>; readonly byId: Record<string, number>; readonly ok: boolean }> {
  const cleanId = draftGroupId.replace(/[^\d]/g, "");
  if (!cleanId) return { byName: {}, byId: {}, ok: false };
  const fetcher = fetchImpl ?? fetch;
  try {
    const resp = await fetcher(
      `${DK_AVAILABLE_PLAYERS_URL}?contestTypeId=21&draftGroupId=${cleanId}`,
      { headers: { "user-agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(4000) },
    );
    if (!resp.ok) return { byName: {}, byId: {}, ok: false };
    const text = await resp.text();
    const parsed = parseDraftKingsSalaryCsv(text);
    const ok = Object.keys(parsed.byName).length > 0;
    return { ...parsed, ok };
  } catch {
    return { byName: {}, byId: {}, ok: false };
  }
}

export async function buildEngineSlate(
  options: EngineSlateOptions,
): Promise<EngineSlateReport> {
  const { season, week, now, minGames = 2 } = options;
  let salaryByName = options.salaryByPlayerName;
  let salaryById = options.salaryByPlayerId;
  if (!salaryByName && !salaryById && options.draftGroupId) {
    const live = await fetchLiveDraftKingsSalaryMap(options.draftGroupId, options.fetchImpl);
    if (live.ok) {
      salaryByName = live.byName;
      salaryById = live.byId;
    }
  }
  const hasSalaryFeed = salaryById !== undefined || salaryByName !== undefined;

  // Real, measured per-game production. Ordered so `take` yields the most
  // RECENT games, which is what a projection window means.
  const stats = await db.playerGameStat.findMany({
    where: { season, seasonType: "REG" },
    orderBy: [{ week: "desc" }, { id: "asc" }],
    select: {
      playerId: true, week: true, team: true, opponent: true,
      fantasyPointsPpr: true, receptions: true, targets: true,
    },
  });

  const players = await db.player.findMany({
    select: { id: true, gsisId: true, fullName: true, position: true, recentTeam: true },
  });
  const byId = new Map(players.map((p) => [p.id, p]));

  const injuries = await db.injury.findMany({
    where: { season },
    select: {
      playerId: true, playerName: true, position: true, team: true,
      reportStatus: true, practiceStatus: true,
    },
  });
  const depth = await db.depthChartEntry.findMany({
    where: { season },
    select: { playerId: true, playerName: true, position: true, team: true, depthRank: true },
  });

  // ── Build the per-player window from MEASURED games only ─────────────────
  interface Win { pts: number; games: number; team: string | null; opp: string | null; }
  const windows = new Map<string, Win>();
  for (const s of stats) {
    if (s.fantasyPointsPpr === null) continue; // absence is silence
    const w = windows.get(s.playerId) ?? { pts: 0, games: 0, team: s.team, opp: s.opponent };
    if (w.games < PROJECTION_WINDOW) {
      w.pts += s.fantasyPointsPpr;
      w.games += 1;
    }
    windows.set(s.playerId, w);
  }

  // Floor/ceiling are the OBSERVED range in the same window — not a model band.
  const ranges = new Map<string, { lo: number; hi: number }>();
  const seen = new Map<string, number>();
  for (const s of stats) {
    if (s.fantasyPointsPpr === null) continue;
    const c = seen.get(s.playerId) ?? 0;
    if (c >= PROJECTION_WINDOW) continue;
    seen.set(s.playerId, c + 1);
    const r = ranges.get(s.playerId) ?? { lo: s.fantasyPointsPpr, hi: s.fantasyPointsPpr };
    r.lo = Math.min(r.lo, s.fantasyPointsPpr);
    r.hi = Math.max(r.hi, s.fantasyPointsPpr);
    ranges.set(s.playerId, r);
  }

  // ── Adjustment layer (TSW-1) over the SAME measured context ─────────────
  const injuryCtx: InjuryContext[] = injuries.map((i) => ({
    playerId: i.playerId ?? "",
    status: injuryStatus(i.reportStatus, i.practiceStatus),
    position: i.position,
    team: i.team,
    reportStatus: i.reportStatus,
    practiceStatus: i.practiceStatus,
  })).filter((i) => i.playerId !== "");

  const depthByTeam: Map<string, PlayerContext[]> = new Map();
  const playerCtx: PlayerContext[] = [];
  for (const d of depth) {
    if (!d.playerId || !d.team) continue;
    const pc: PlayerContext = {
      playerId: d.playerId, name: d.playerName, position: d.position,
      team: d.team, season, week, depthRank: d.depthRank,
    };
    playerCtx.push(pc);
    const arr = depthByTeam.get(d.team) ?? [];
    arr.push(pc);
    depthByTeam.set(d.team, arr);
  }

  const adjustments = computeAdjustments({
    injuries: injuryCtx,
    players: playerCtx,
    starters: [...depthByTeam.values()].flat().filter((p) => p.depthRank === 1),
    magnitudes: options.magnitudes,
    now,
  });
  const rollup = rollUpByPlayer(adjustments);
  const adjustmentsCalibrated = adjustmentsMayMovePublished(adjustments);

  // ── Assemble the slate ──────────────────────────────────────────────────
  const out: DfsPlayer[] = [];
  const dropped: EngineSlateReport["dropped"] extends ReadonlyArray<infer T> ? T[] : never[] = [];
  const teamSet = options.teams ? new Set(options.teams) : null;

  for (const [playerId, w] of windows) {
    const meta = byId.get(playerId);
    if (!meta) continue;
    const pos = parsePosition(meta.position);
    const dfsPos = POS_TO_DFS[pos];
    if (!dfsPos) continue; // no invented position

    const team = options.teamByPlayerId?.[playerId] ?? w.team ?? meta.recentTeam ?? "";
    if (teamSet && !teamSet.has(team)) continue; // not on this slate — no row

    if (w.games < minGames) {
      dropped.push({
        playerId, name: meta.fullName, games: w.games,
        reason: `only ${w.games} measured game(s); a projection needs ${minGames}`,
      });
      continue;
    }

    const proj = w.pts / w.games;
    const r = ranges.get(playerId) ?? { lo: proj, hi: proj };

    // Apply the measured fantasy-point adjustment through the promotion gate:
    // an uncalibrated default computes in shadow but must not move a published
    // projection (weight 0 until calibrated).
    let finalProj = proj;
    const fp = rollup.get(playerId)?.find((x) => x.target === "fantasy_points");
    if (fp) finalProj = applyFantasyAdjustment(proj, fp.net, adjustmentsCalibrated);

    const salary =
      salaryById?.[playerId] ??
      salaryByName?.[normalizePlayerNameKey(meta.fullName)];

    if (hasSalaryFeed && (salary === undefined || salary <= 0)) {
      dropped.push({
        playerId,
        name: meta.fullName,
        games: w.games,
        reason: "missing live DraftKings salary — zero-salary fiction blocked",
      });
      continue;
    }

    out.push({
      id: playerId,
      name: meta.fullName,
      pos: dfsPos,
      team,
      opp: options.opponentByTeam?.[team] ?? w.opp ?? "",
      salary: salary ?? 0,
      proj: round2(finalProj),
      // Shift the observed band by the same adjustment, keeping it a band the
      // data actually produced.
      floor: round2(r.lo + (finalProj - proj)),
      ceiling: round2(r.hi + (finalProj - proj)),
      own: NEUTRAL_OWNERSHIP,
    });
  }

  return {
    players: out,
    dropped,
    adjustmentCount: adjustments.length,
    adjustmentsCalibrated,
    salaryIsReal: hasSalaryFeed,
    ownershipIsAssumed: true,
    window: PROJECTION_WINDOW,
    season,
    week,
  };
}

const round2 = (n: number): number => Math.round(n * 100) / 100;

function injuryStatus(
  report: string | null,
  practice: string | null,
): InjuryContext["status"] {
  // Practice participation is the later, more informative word (TSW-1 §2).
  const pick = (raw: string | null): InjuryContext["status"] | null => {
    if (!raw) return null;
    const v = raw.trim().toUpperCase();
    if (v === "OUT" || v === "DOUBTFUL" || v === "QUESTIONABLE" || v === "PROBABLE") return v;
    if (v.includes("OUT")) return "OUT";
    if (v.includes("DOUBTFUL")) return "DOUBTFUL";
    if (v.includes("QUESTION")) return "QUESTIONABLE";
    if (v.includes("LIMITED") || v.includes("PARTIAL")) return "QUESTIONABLE";
    if (v.includes("FULL") || v.includes("ACTIVE")) return "ACTIVE";
    return null;
  };
  return pick(practice) ?? pick(report) ?? "UNKNOWN";
}

/**
 * Register the engine-backed provider so `activeDfsSlate()` stops returning the
 * illustrative fixture. Idempotent: registering twice is a no-op re-set, and
 * passing an empty slate does NOT fall back to the sample — a live provider
 * that finds nothing returns nothing, which is the honest state.
 */
export function registerEngineDfsProvider(
  options: EngineSlateOptions,
): { provider: DfsSlateProvider; cache: EngineSlateReport | null } {
  let cache: EngineSlateReport | null = null;
  const provider: DfsSlateProvider = {
    name: `GSE engine (season ${options.season} week ${options.week})`,
    live: true,
    slate: () => cache?.players ?? [],
  };
  registerDfsSlateProvider(provider);
  return {
    provider,
    get cache() { return cache; },
    set cache(v: EngineSlateReport | null) { cache = v; },
  } as { provider: DfsSlateProvider; cache: EngineSlateReport | null };
}
