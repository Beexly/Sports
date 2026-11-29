import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";

export const dynamic = "force-dynamic";
export const revalidate = 0;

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
  readonly soft_line: number;
  readonly sharp_line: number;
  readonly line_gap?: number;
  readonly fair_prob: number;
  readonly conviction_score: number;
  readonly ev_5flex_pct: number;
  readonly ev_6flex_pct: number;
  readonly kelly_units: number;
  readonly snapshot_age_minutes: number | null;
}

export interface CorrelatedSlipRow {
  readonly sport: string;
  readonly team: string;
  readonly book: string;
  readonly correlation_rho: number;
  readonly combined_ev_score: number;
  readonly legs: readonly string[];
}

export interface EvBoardPayload {
  readonly generated_at: string;
  readonly source?: "live" | "live_cached" | "disk_fallback";
  readonly counts: {
    readonly total_edges: number;
    readonly sharp_vs_soft?: number;
    readonly cross_book_gaps?: number;
    readonly correlated_slips: number;
    readonly by_sport: Readonly<Record<string, number>>;
  };
  readonly edges: readonly EvOpportunityRow[];
  readonly correlated_slips: readonly CorrelatedSlipRow[];
}

const MEMORY_CACHE_TTL_MS = 5 * 60 * 1000;
const LAST_GOOD_LIVE_TTL_MS = 15 * 60 * 1000;
let cachedBoard: { expiresAt: number; payload: EvBoardPayload } | null = null;
let lastGoodLiveBoard: { capturedAt: number; payload: EvBoardPayload } | null = null;

function readDiskEvBoard(): EvBoardPayload | null {
  const candidates = [
    path.resolve(process.cwd(), "data", "ev", "live_ev_board.json"),
    path.resolve(process.cwd(), "..", "..", "data", "ev", "live_ev_board.json"),
  ];
  for (const p of candidates) {
    try {
      if (!fs.existsSync(p)) continue;
      const parsed = JSON.parse(fs.readFileSync(p, "utf-8")) as Partial<EvBoardPayload>;
      if (parsed && Array.isArray(parsed.edges)) {
        const rawBySport = parsed.counts?.by_sport ?? {};
        const correlatedSlips = Array.isArray(parsed.correlated_slips)
          ? parsed.correlated_slips
          : [];
        return {
          generated_at:
            typeof parsed.generated_at === "string" && parsed.generated_at.trim()
              ? parsed.generated_at
              : new Date(0).toISOString(),
          counts: {
            total_edges:
              typeof parsed.counts?.total_edges === "number"
                ? parsed.counts.total_edges
                : parsed.edges.length,
            sharp_vs_soft: parsed.counts?.sharp_vs_soft,
            cross_book_gaps: parsed.counts?.cross_book_gaps,
            correlated_slips:
              typeof parsed.counts?.correlated_slips === "number"
                ? parsed.counts.correlated_slips
                : correlatedSlips.length,
            by_sport: {
              NFL: rawBySport["NFL"] ?? 0,
              NBA: rawBySport["NBA"] ?? 0,
              NHL: rawBySport["NHL"] ?? 0,
              CFB: rawBySport["CFB"] ?? 0,
            },
          },
          edges: parsed.edges,
          correlated_slips: correlatedSlips,
        };
      }
    } catch {
      // Ignore unreadable cache file
    }
  }
  return null;
}

function normalizeName(raw: string): string {
  return raw
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ")
    .replace(/\b(jr|sr|ii|iii|iv)\b/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

const STAT_ALIASES: Readonly<Record<string, string>> = {
  passing_yds: "pass_yds",
  passing_yards: "pass_yds",
  pass_yards: "pass_yds",
  pass_yds: "pass_yds",
  passing_tds: "pass_tds",
  pass_tds: "pass_tds",
  passing_attempts: "pass_att",
  pass_attempts: "pass_att",
  pass_att: "pass_att",
  passing_completions: "pass_completions",
  pass_completions: "pass_completions",
  completions: "pass_completions",
  rushing_yds: "rush_yds",
  rush_yards: "rush_yds",
  rushing_yards: "rush_yds",
  rush_yds: "rush_yds",
  rushing_attempts: "rush_att",
  rush_attempts: "rush_att",
  rush_att: "rush_att",
  receiving_yds: "rec_yds",
  receiving_yards: "rec_yds",
  rec_yards: "rec_yds",
  rec_yds: "rec_yds",
  receptions: "receptions",
  rush_plus_rec_yds: "rush_rec_yds",
  rushing_receiving_yards: "rush_rec_yds",
  rush_receiving_yds: "rush_rec_yds",
  rush_rec_yds: "rush_rec_yds",
  pass_rush_yds: "pass_rush_yds",
  passing_rushing_yards: "pass_rush_yds",
  longest_reception: "long_rec",
  longest_rush: "long_rush",
  longest_completion: "long_comp",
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
  pts_rebs_asts: "pra",
  points_rebs_asts: "pra",
  pra: "pra",
  three_pointers_made: "threes",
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
  field_goals_made: "fg_made",
  fg_made: "fg_made",
  kicking_points: "kicking_points",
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
): CorrelatedSlipRow[] {
  const byTeam = new Map<string, EvOpportunityRow[]>();
  for (const edge of edges) {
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

function normStat(raw: string): string {
  const k = raw.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
  return STAT_ALIASES[k] ?? k;
}

const DISCRETE_COUNT_STATS = new Set([
  "receptions",
  "pass_tds",
  "threes",
  "sog",
  "goals",
  "blocked_shots",
  "fg_made",
  "ast",
  "reb",
]);

function estimateScaleAwareFairProb(statKey: string, softLine: number, sharpLine: number): number {
  const gap = Math.abs(sharpLine - softLine);
  const base = Math.max(0.75, (softLine + sharpLine) * 0.5);
  // Discrete count stats have std ~ sqrt(mean * 1.18); yardage stats have std ~ 0.34 * mean + 6
  const sigma = DISCRETE_COUNT_STATS.has(statKey)
    ? Math.sqrt(base * 1.18)
    : Math.max(4.5, base * 0.32 + 5.0);
  const zShift = gap / Math.max(0.65, sigma);
  const p = 1 / (1 + Math.exp(-1.58 * zShift));
  return Math.min(0.645, Math.max(0.535, p));
}

async function sleepMs(ms: number): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchPrizePicksWithRetry(ppId: number): Promise<Response> {
  const url = `https://partner-api.prizepicks.com/projections?league_id=${ppId}&per_page=500&single_stat=true`;
  const first = await fetch(url, {
    headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
    signal: AbortSignal.timeout(3000),
  });
  if (first.status !== 429) return first;
  await sleepMs(200);
  return fetch(url, {
    headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
    signal: AbortSignal.timeout(3000),
  });
}

async function fetchLiveCrossBookBoard(): Promise<EvBoardPayload> {
  const sports: Array<{ sport: string; ppId: number; udId: string; delayMs: number }> = [
    { sport: "NFL", ppId: 9, udId: "NFL", delayMs: 0 },
    { sport: "NBA", ppId: 7, udId: "NBA", delayMs: 120 },
    { sport: "NHL", ppId: 8, udId: "NHL", delayMs: 240 },
  ];
  const edges: EvOpportunityRow[] = [];
  const bySport: Record<string, number> = { NFL: 0, NBA: 0, NHL: 0, CFB: 0 };

  // Fetch all 3 leagues concurrently with a 120ms stagger to avoid 429 throttling
  // while keeping /ev cold load under 2 seconds.
  await Promise.allSettled(
    sports.map(async ({ sport, ppId, udId, delayMs }) => {
      if (delayMs > 0) await sleepMs(delayMs);
      const [ppRes, udRes] = await Promise.all([
        fetchPrizePicksWithRetry(ppId),
        fetch(`https://api.underdogfantasy.com/v2/over_under_lines?product=fantasy&sport_id=${udId}`, {
          headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
          signal: AbortSignal.timeout(3000),
        }),
      ]);
      if (!ppRes.ok || !udRes.ok) return;
      const [ppJson, udJson] = (await Promise.all([ppRes.json(), udRes.json()])) as [
        {
          data?: Array<{
            attributes?: {
              odds_type?: string;
              stat_type?: string;
              line_score?: unknown;
              updated_at?: string;
              start_time?: string;
              status?: string;
              is_promo?: boolean;
              flash_sale_line_score?: unknown;
            };
            relationships?: { new_player?: { data?: { id?: string } } };
          }>;
          included?: Array<{ type?: string; id?: string; attributes?: { display_name?: string; name?: string; team?: string } }>;
        },
        {
          over_under_lines?: Array<{
            status?: string;
            stat_value?: unknown;
            updated_at?: string;
            expires_at?: string;
            over_under?: { appearance_stat?: { appearance_id?: string; stat?: string; display_stat?: string } };
            options?: Array<{ choice?: string; payout_multiplier?: unknown; decimal_price?: unknown }>;
          }>;
          appearances?: Array<{ id?: string; player_id?: string }>;
          players?: Array<{ id?: string; first_name?: string; last_name?: string; team_name?: string; team?: string }>;
        },
      ];

      const ppPlayers = new Map<string, { name: string; team: string }>();
      for (const inc of ppJson.included ?? []) {
        if (inc.type === "new_player" && inc.id) {
          const name = inc.attributes?.display_name || inc.attributes?.name || "";
          if (name && !name.includes("+")) ppPlayers.set(inc.id, { name, team: inc.attributes?.team || "" });
        }
      }
      const ppMap = new Map<string, { name: string; team: string; stat: string; statKey: string; line: number; startMs: number }>();
      for (const row of ppJson.data ?? []) {
        const attrs = row.attributes;
        if (!attrs || (attrs.odds_type && attrs.odds_type !== "standard")) continue;
        if (attrs.is_promo === true || attrs.flash_sale_line_score != null) continue;
        if (attrs.status && attrs.status !== "pre_game") continue;
        const pid = row.relationships?.new_player?.data?.id;
        const p = pid ? ppPlayers.get(pid) : undefined;
        const line = Number(attrs.line_score);
        if (!p || !attrs.stat_type || !Number.isFinite(line)) continue;
        const statKey = normStat(attrs.stat_type);
        if (EXCLUDED_CROSSBOOK_STATS.has(statKey)) continue;
        const startMs = attrs.start_time ? Date.parse(attrs.start_time) : Number.POSITIVE_INFINITY;
        const mapKey = `${normalizeName(p.name)}|${statKey}`;
        const prev = ppMap.get(mapKey);
        if (!prev || startMs < prev.startMs) {
          ppMap.set(mapKey, {
            name: p.name,
            team: p.team,
            stat: attrs.stat_type,
            statKey,
            line,
            startMs,
          });
        }
      }

      const appToPl = new Map<string, string>();
      for (const a of udJson.appearances ?? []) {
        if (a.id && a.player_id) appToPl.set(a.id, a.player_id);
      }
      const udPlayers = new Map<string, { name: string; team: string }>();
      for (const pl of udJson.players ?? []) {
        if (pl.id) {
          udPlayers.set(pl.id, {
            name: `${pl.first_name ?? ""} ${pl.last_name ?? ""}`.trim(),
            team: pl.team_name || pl.team || "",
          });
        }
      }

      const udSeen = new Set<string>();
      for (const item of udJson.over_under_lines ?? []) {
        if (item.status !== "active") continue;
        const opts = item.options ?? [];
        let nonStandardMult = false;
        for (const opt of opts) {
          const mult = opt.payout_multiplier != null ? Number(opt.payout_multiplier) : NaN;
          if (Number.isFinite(mult) && Math.abs(mult - 1.0) > 0.12) {
            nonStandardMult = true;
            break;
          }
        }
        if (nonStandardMult) continue;
        const line = Number(item.stat_value);
        const stat = item.over_under?.appearance_stat;
        const pid = stat?.appearance_id ? appToPl.get(stat.appearance_id) : undefined;
        const p = pid ? udPlayers.get(pid) : undefined;
        const rawStat = stat?.stat || stat?.display_stat || "";
        if (!p || !rawStat || !Number.isFinite(line)) continue;
        const statKey = normStat(rawStat);
        if (EXCLUDED_CROSSBOOK_STATS.has(statKey)) continue;
        const mapKey = `${normalizeName(p.name)}|${statKey}`;
        if (udSeen.has(mapKey)) continue;
        const pp = ppMap.get(mapKey);
        if (!pp) continue;
        const udMs = item.expires_at ? Date.parse(item.expires_at) : Number.NaN;
        if (Number.isFinite(pp.startMs) && Number.isFinite(udMs) && Math.abs(pp.startMs - udMs) > 14 * 3600 * 1000) {
          continue;
        }
        udSeen.add(mapKey);

        const gap = Math.abs(pp.line - line);
        const rel = gap / Math.max(1, Math.min(pp.line, line));
        if (gap < 0.5 || (gap < 1.0 && rel < 0.04)) continue;

        const pickPp = pp.line < line;
        const softLine = pickPp ? pp.line : line;
        const sharpLine = pickPp ? line : pp.line;
        const fairProb = estimateScaleAwareFairProb(statKey, softLine, sharpLine);
        const ev5 = ((fairProb - 0.5434) / 0.5434) * 100;
        const ev6 = ((fairProb - 0.5421) / 0.5421) * 100;
        if (ev6 < 3.0) continue;
        edges.push({
          id: `live_${sport}_${normalizeName(p.name)}_${statKey}`,
          edge_type: "CROSS_BOOK_LINE_GAP",
          sport,
          book: pickPp ? "PrizePicks" : "Underdog",
          compare_book: pickPp ? "Underdog" : "PrizePicks",
          player_name: pp.name,
          team: pp.team || p.team,
          stat_display: pp.stat,
          stat_key: statKey,
          direction: "OVER",
          soft_line: softLine,
          sharp_line: sharpLine,
          line_gap: Math.round(gap * 100) / 100,
          fair_prob: Math.round(fairProb * 10000) / 10000,
          conviction_score: Math.min(92, Math.max(55, Math.round(fairProb * 100))),
          ev_5flex_pct: Math.round(ev5 * 100) / 100,
          ev_6flex_pct: Math.round(ev6 * 100) / 100,
          kelly_units: Math.round(Math.min(1.5, Math.max(0.25, ev5 * 0.08)) * 100) / 100,
          snapshot_age_minutes: 0,
        });
        bySport[sport] = (bySport[sport] ?? 0) + 1;
      }
    }),
  );

  edges.sort((a, b) => b.ev_5flex_pct - a.ev_5flex_pct);
  const correlatedSlips = buildCorrelatedSlips(edges, 8);
  return {
    generated_at: new Date().toISOString(),
    counts: {
      total_edges: edges.length,
      cross_book_gaps: edges.length,
      correlated_slips: correlatedSlips.length,
      by_sport: bySport,
    },
    edges,
    correlated_slips: correlatedSlips,
  };
}

function enrichBoardWithCorrelatedSlips(payload: EvBoardPayload): EvBoardPayload {
  if (payload.correlated_slips.length > 0 || payload.edges.length === 0) {
    return payload;
  }
  const correlatedSlips = buildCorrelatedSlips(payload.edges, 8);
  return {
    ...payload,
    counts: {
      ...payload.counts,
      correlated_slips: correlatedSlips.length,
    },
    correlated_slips: correlatedSlips,
  };
}

export async function loadEvBoard(): Promise<EvBoardPayload> {
  const now = Date.now();
  const disk = readDiskEvBoard();
  const diskGeneratedMs = disk ? Date.parse(disk.generated_at) : Number.NaN;
  const cachedGeneratedMs = cachedBoard ? Date.parse(cachedBoard.payload.generated_at) : Number.NaN;
  const diskIsNewerThanCache =
    Boolean(disk && disk.edges.length > 0) &&
    Number.isFinite(diskGeneratedMs) &&
    (!Number.isFinite(cachedGeneratedMs) || diskGeneratedMs > cachedGeneratedMs);

  if (cachedBoard && cachedBoard.expiresAt > now && !diskIsNewerThanCache) {
    return cachedBoard.payload;
  }
  const recentGoodLive =
    lastGoodLiveBoard && now - lastGoodLiveBoard.capturedAt < LAST_GOOD_LIVE_TTL_MS
      ? ({ ...lastGoodLiveBoard.payload, source: "live_cached" as const })
      : null;
  if (disk && disk.edges.length > 0 && (!recentGoodLive || diskIsNewerThanCache)) {
    const ageMs = now - diskGeneratedMs;
    if (Number.isFinite(ageMs) && ageMs < 30 * 60 * 1000) {
      const enriched = { ...enrichBoardWithCorrelatedSlips(disk), source: "disk_fallback" as const };
      cachedBoard = { expiresAt: now + MEMORY_CACHE_TTL_MS, payload: enriched };
      return enriched;
    }
  }
  const fallbackPayload = recentGoodLive ?? (disk ? { ...enrichBoardWithCorrelatedSlips(disk), source: "disk_fallback" as const } : null);
  const livePromise = fetchLiveCrossBookBoard();
  const payload = await Promise.race([
    livePromise.then((live) => {
      if (live.edges.length > 0) {
        const tagged = { ...live, source: "live" as const };
        lastGoodLiveBoard = { capturedAt: Date.now(), payload: tagged };
        return tagged;
      }
      return fallbackPayload ?? { ...live, source: "live" as const };
    }),
    new Promise<EvBoardPayload | null>((resolve) =>
      setTimeout(() => resolve(fallbackPayload), 3600),
    ),
  ]).then((fast) => fast ?? livePromise);
  void livePromise.then((live) => {
    if (live.edges.length > 0) {
      const tagged = { ...live, source: "live" as const };
      lastGoodLiveBoard = { capturedAt: Date.now(), payload: tagged };
      cachedBoard = { expiresAt: Date.now() + MEMORY_CACHE_TTL_MS, payload: tagged };
    }
  });
  cachedBoard = { expiresAt: now + MEMORY_CACHE_TTL_MS, payload };
  return payload;
}

export async function GET(): Promise<NextResponse> {
  const [board, viewer] = await Promise.all([loadEvBoard(), getViewerEntitlements()]);
  const isPro = Boolean(viewer.canSeePremiumPicks || viewer.canUseFantasyFull);
  const edges = isPro ? board.edges : board.edges.slice(0, 3);
  const correlatedSlips = isPro ? board.correlated_slips : [];

  return NextResponse.json(
    {
      unlocked: isPro,
      source: board.source ?? "live",
      generatedAt: board.generated_at,
      counts: board.counts,
      edges,
      correlatedSlips,
      hiddenCount: Math.max(0, board.edges.length - edges.length),
    },
    {
      status: 200,
      headers: {
        "Cache-Control": "no-store, max-age=0",
      },
    },
  );
}
