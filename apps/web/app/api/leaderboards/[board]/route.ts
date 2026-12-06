import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { loadEvBoard } from "@/app/api/ev/route";
import { buildNbaPropsPayloadAsync } from "@/app/api/props/nba/route";
import {
  LEADERBOARD_BOARD_TTL_SECONDS,
  isLeaderboardBoard,
  queryTopLeaderboard,
  upsertSortedLeaderboard,
  type LeaderboardBoard,
  type SortedLeaderboardEntry,
  type SortedLeaderboardInputEntry,
} from "@/lib/cache/sorted-set-leaderboard";
import { isNeonSleepWindow } from "@/lib/cron/neon-sleep-window";
import { isUpcomingNflMatchup } from "@/lib/nfl-analytics/live-game-filter";
import {
  FREE_PROPS_PREVIEW_LIMIT,
  selectUniquePlayerProps,
} from "@/lib/nfl-analytics/props-preview";
import type { MatchupHubSnapshot } from "@/lib/matchups/matchup-hubs-types";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";
import { getEntitlements } from "@sports/types";

export const dynamic = "force-dynamic";

const VALID_SPORTS = new Set(["ALL", "NFL", "NBA", "NHL", "CFB"]);

interface RouteContext {
  params: { board: string };
}

interface RawDkPoolPlayer {
  readonly id?: string;
  readonly name?: string;
  readonly pos?: string;
  readonly team?: string;
  readonly opp?: string;
  readonly salary?: number;
  readonly proj?: number;
  readonly floor?: number;
  readonly ceiling?: number;
  readonly projOwn?: number;
  readonly leverage?: number;
  readonly depthRole?: string;
  readonly matchupTags?: readonly string[];
}

interface RawDkPoolFile {
  readonly season?: number;
  readonly week?: number;
  readonly generatedUtc?: string;
  readonly players?: readonly RawDkPoolPlayer[];
}

interface RawNflPropHitRateRow {
  readonly id?: string;
  readonly playerId?: string;
  readonly name?: string;
  readonly team?: string;
  readonly opp?: string;
  readonly matchup?: string;
  readonly pos?: string;
  readonly book?: string;
  readonly propType?: string;
  readonly line?: number;
  readonly openLine?: number | null;
  readonly recommendedSide?: string;
  readonly bestOdds?: number | null;
  readonly l5Rate?: number | null;
  readonly l10Rate?: number | null;
  readonly seasonRate?: number | null;
  readonly modelProjection?: number | null;
  readonly confidence?: number;
  readonly evPct?: number;
  readonly edgePct?: number;
}

interface RawNflPropsSnapshotFile {
  readonly rows?: readonly RawNflPropHitRateRow[];
}

function readJsonSnapshot<T>(relativeSegments: readonly string[]): T | null {
  const candidates = [
    path.resolve(process.cwd(), ...relativeSegments),
    path.resolve(process.cwd(), "apps", "web", ...relativeSegments),
  ];
  for (const candidate of candidates) {
    try {
      if (!fs.existsSync(candidate)) continue; // nosemgrep
      return JSON.parse(fs.readFileSync(candidate, "utf-8")) as T; // nosemgrep
    } catch {
      // Try next candidate
    }
  }
  return null;
}

function parseLimit(raw: string | null): number {
  if (!raw) return 25;
  const parsed = Number(raw);
  if (!Number.isFinite(parsed)) return 25;
  return Math.max(1, Math.min(100, Math.round(parsed)));
}

function parseSport(raw: string | null): string {
  if (!raw) return "ALL";
  const upper = raw.trim().toUpperCase();
  return VALID_SPORTS.has(upper) ? upper : "ALL";
}

function parseScope(raw: string | null): string {
  const trimmed = (raw ?? "live").trim().toLowerCase();
  return trimmed.length > 0 ? trimmed.replace(/[^a-z0-9_-]+/g, "_") : "live";
}

async function hydrateBoardEntries(
  board: LeaderboardBoard,
  sport: string,
  request: Request,
): Promise<SortedLeaderboardInputEntry<Record<string, unknown>>[]> {
  if (board === "ev") {
    const evBoard = await loadEvBoard();
    const scoped =
      sport === "ALL"
        ? evBoard.edges
        : evBoard.edges.filter((edge) => edge.sport.toUpperCase() === sport);
    return scoped.map((edge) => ({
      memberId: edge.id,
      score: Number((edge.ev_5flex_pct + edge.conviction_score * 0.001).toFixed(4)),
      payload: edge as unknown as Record<string, unknown>,
    }));
  }

  if (board === "props") {
    const out: SortedLeaderboardInputEntry<Record<string, unknown>>[] = [];
    if (sport === "ALL" || sport === "NFL") {
      const nflSnap = readJsonSnapshot<RawNflPropsSnapshotFile>([
        "lib",
        "nfl-analytics",
        "props-hit-rates-snapshot.json",
      ]);
      for (const row of nflSnap?.rows ?? []) {
        if (!row.id) continue;
        if (!isUpcomingNflMatchup(row.matchup, row.team)) continue;
        const ev = typeof row.evPct === "number" ? row.evPct : 0;
        const conf = typeof row.confidence === "number" ? row.confidence : 0;
        const edge = typeof row.edgePct === "number" ? row.edgePct : 0;
        const score = Number((ev * 100 + conf * 10 + edge).toFixed(4));
        out.push({
          memberId: `NFL:${row.id}`,
          score,
          payload: {
            ...row,
            sport: "NFL",
          },
        });
      }
    }
    if (sport === "ALL" || sport === "NBA") {
      const nbaPayload = await buildNbaPropsPayloadAsync(request);
      for (const row of nbaPayload.rows) {
        const displayConviction = Number.parseInt(row.convictionDisplay, 10);
        const conv = Number.isFinite(displayConviction) ? displayConviction : row.conviction;
        const score = Number(
          ((row.isPaperPlay ? 1000 : 0) + conv * 10 + row.edgePct).toFixed(4),
        );
        out.push({
          memberId: `NBA:${row.id}`,
          score,
          payload: {
            ...row,
            sport: "NBA",
          },
        });
      }
    }
    return out.sort((a, b) => b.score - a.score);
  }

  if (board === "dfs") {
    if (sport !== "ALL" && sport !== "NFL") {
      return [];
    }
    const pool = readJsonSnapshot<RawDkPoolFile>(["lib", "fantasy", "active-dk-nfl-pool.json"]);
    const entries: SortedLeaderboardInputEntry<Record<string, unknown>>[] = [];
    for (const player of pool?.players ?? []) {
      if (!player.id || !player.name) continue;
      const proj = typeof player.proj === "number" ? player.proj : 0;
      const leverage = typeof player.leverage === "number" ? player.leverage : 0;
      const score = Number((proj + leverage * 2).toFixed(4));
      entries.push({
        memberId: player.id,
        score,
        payload: {
          id: player.id,
          sport: "NFL",
          name: player.name,
          pos: player.pos ?? "",
          team: player.team ?? "",
          opp: player.opp ?? "",
          salary: player.salary ?? 0,
          proj,
          floor: player.floor ?? 0,
          ceiling: player.ceiling ?? 0,
          projOwn: player.projOwn ?? 0,
          leverage,
          depthRole: player.depthRole ?? "",
          matchupTags: player.matchupTags ?? [],
        },
      });
    }
    return entries.sort((a, b) => b.score - a.score);
  }

  // board === "trends"
  if (sport !== "ALL" && sport !== "NFL") {
    return [];
  }
  const matchups = readJsonSnapshot<MatchupHubSnapshot>([
    "lib",
    "matchups",
    "matchup-hubs-snapshot.json",
  ]);
  const entries: SortedLeaderboardInputEntry<Record<string, unknown>>[] = [];
  for (const game of matchups?.games ?? []) {
    for (const categoryBlock of game.bettingTrends ?? []) {
      categoryBlock.items.forEach((item, idx) => {
        const sampleBoost = Math.min(20, item.sample);
        const hotMultiplier = item.isHot ? 1.15 : 1;
        const score = Number((item.ratePct * hotMultiplier + sampleBoost).toFixed(4));
        const catSlug = categoryBlock.category.toLowerCase().replace(/[^a-z0-9]+/g, "_");
        entries.push({
          memberId: `${game.gameId}:${catSlug}:${idx}`,
          score,
          payload: {
            gameId: game.gameId,
            sport: "NFL",
            matchup: game.matchup,
            category: categoryBlock.category,
            team: item.team,
            text: item.text,
            hits: item.hits,
            sample: item.sample,
            ratePct: item.ratePct,
            isHot: item.isHot,
          },
        });
      });
    }
  }
  return entries.sort((a, b) => b.score - a.score);
}

function buildCacheControlHeader(board: LeaderboardBoard, isPaidMember: boolean): string {
  if (board === "props" || board === "ev") {
    return isPaidMember
      ? "private, no-store, max-age=0"
      : "no-store, max-age=0";
  }
  const ttl = LEADERBOARD_BOARD_TTL_SECONDS[board];
  const maxAge = Math.min(60, Math.max(15, Math.floor(ttl / 4)));
  const sMaxAge = Math.min(180, ttl);
  return `public, max-age=${maxAge}, s-maxage=${sMaxAge}, stale-while-revalidate=${sMaxAge * 2}`;
}

function applyLeaderboardPropCap(
  board: LeaderboardBoard,
  entries: readonly SortedLeaderboardEntry<Record<string, unknown>>[],
  isPaidMember: boolean,
): readonly SortedLeaderboardEntry<Record<string, unknown>>[] {
  if (isPaidMember || (board !== "props" && board !== "ev")) {
    return entries;
  }
  return selectUniquePlayerProps(
    entries,
    (e) =>
      String(
        e.payload?.name ??
          e.payload?.player_name ??
          e.payload?.player ??
          e.memberId,
      ),
    FREE_PROPS_PREVIEW_LIMIT,
  );
}

export async function GET(request: Request, context: RouteContext): Promise<NextResponse> {
  const rawBoard = (context.params?.board ?? "").trim().toLowerCase();
  if (!isLeaderboardBoard(rawBoard)) {
    return NextResponse.json(
      { ok: false, error: "Invalid leaderboard board. Expected one of: ev, props, dfs, trends." },
      { status: 400 },
    );
  }
  const board: LeaderboardBoard = rawBoard;

  const url = new URL(request.url);
  const sport = parseSport(url.searchParams.get("sport"));
  const limit = parseLimit(url.searchParams.get("limit"));
  const scope = parseScope(url.searchParams.get("scope"));

  // Enforce entitlements server-side while honoring the 02:30-06:30 CT Neon sleep window.
  const viewer = isNeonSleepWindow()
    ? getEntitlements("FREE")
    : await getViewerEntitlements().catch(() => getEntitlements("FREE"));
  const isPaidMember = Boolean(viewer?.canSeePremiumPicks || viewer?.canUseFantasyFull);

  const cached = await queryTopLeaderboard<Record<string, unknown>>({
    board,
    sport,
    scope,
    limit: board === "props" || board === "ev" ? Math.max(limit, 100) : limit,
  });

  if (cached.hit && cached.entries.length > 0) {
    const visibleCached = applyLeaderboardPropCap(board, cached.entries, isPaidMember).slice(
      0,
      limit,
    );
    return NextResponse.json(
      {
        ok: true,
        board,
        sport,
        scope,
        unlocked: isPaidMember || (board !== "props" && board !== "ev"),
        cacheBackend: cached.backend,
        cacheHit: true,
        total: visibleCached.length,
        entries: visibleCached,
      },
      {
        status: 200,
        headers: {
          "Cache-Control": buildCacheControlHeader(board, isPaidMember),
          "X-GSE-Leaderboard-Backend": cached.backend,
        },
      },
    );
  }

  const hydrated = await hydrateBoardEntries(board, sport, request);
  let cacheBackend = cached.backend;
  if (hydrated.length > 0) {
    try {
      const upsertRes = await Promise.race([
        upsertSortedLeaderboard({
          board,
          sport,
          scope,
          entries: hydrated,
        }),
        new Promise<null>((resolve) => setTimeout(() => resolve(null), 800)),
      ]);
      if (upsertRes) {
        cacheBackend = upsertRes.backend;
      }
    } catch {
      // Keep hydrated payload available even if cache write times out
    }
  }

  const topEntries = applyLeaderboardPropCap(
    board,
    hydrated.map((entry) => ({
      memberId: entry.memberId,
      score: entry.score,
      payload: entry.payload,
    })),
    isPaidMember,
  ).slice(0, limit);

  return NextResponse.json(
    {
      ok: true,
      board,
      sport,
      scope,
      unlocked: isPaidMember || (board !== "props" && board !== "ev"),
      cacheBackend,
      cacheHit: false,
      total: topEntries.length,
      entries: topEntries,
    },
    {
      status: 200,
      headers: {
        "Cache-Control": buildCacheControlHeader(board, isPaidMember),
        "X-GSE-Leaderboard-Backend": cacheBackend,
      },
    },
  );
}
