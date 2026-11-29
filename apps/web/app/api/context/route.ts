import fs from "node:fs";
import path from "node:path";
import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";

interface ContextInjuryEntry {
  readonly player?: string;
  readonly position?: string;
  readonly status?: string;
  readonly short_comment?: string;
}

interface RawContextSnapshot {
  readonly schema?: string;
  readonly generated_at_utc?: string;
  readonly ml_sidecar?: {
    readonly url?: string;
    readonly status?: string;
    readonly consensus_eligible?: readonly string[];
  };
  readonly scoreboard?: {
    readonly season?: number;
    readonly week?: number;
    readonly game_count?: number;
    readonly status_counts?: Readonly<Record<string, number>>;
    readonly games?: ReadonlyArray<{
      readonly event_id?: string;
      readonly matchup?: string;
      readonly home_team?: string;
      readonly away_team?: string;
      readonly kickoff_utc?: string;
      readonly status?: string;
      readonly home_score?: number;
      readonly away_score?: number;
      readonly venue?: string;
      readonly indoor?: boolean;
      readonly roof?: string;
      readonly referee?: {
        readonly status?: string;
        readonly crew_name?: string | null;
        readonly delta_total_pts?: number;
        readonly tempo_drag?: number;
      };
      readonly weather?: Readonly<Record<string, unknown>>;
      readonly weather_source?: string;
    }>;
  };
  readonly injuries?: {
    readonly teams_tracked?: number;
    readonly total_tracked_players?: number;
    readonly counts_by_status?: Readonly<Record<string, number>>;
    readonly by_team?: Readonly<Record<string, readonly ContextInjuryEntry[]>>;
  };
}

const ESPN_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard";
const MEMORY_CACHE_TTL_MS = 5 * 60 * 1000;
const STALE_DISK_MS = 6 * 60 * 60 * 1000;

let cachedContext: { expiresAt: number; source: string; snapshot: RawContextSnapshot } | null = null;

function readDiskContextSnapshot(): RawContextSnapshot | null {
  const candidates = [
    path.resolve(process.cwd(), "data", "live", "current_nfl_context_snapshot.json"),
    path.resolve(process.cwd(), "..", "..", "data", "live", "current_nfl_context_snapshot.json"),
  ];
  for (const p of candidates) {
    try {
      if (!fs.existsSync(p)) continue;
      const parsed = JSON.parse(fs.readFileSync(p, "utf-8")) as RawContextSnapshot;
      if (parsed && parsed.scoreboard && Array.isArray(parsed.scoreboard.games)) {
        return parsed;
      }
    } catch {
      // Ignore unreadable snapshot file
    }
  }
  return null;
}

async function fetchEspnLiveFallback(): Promise<RawContextSnapshot> {
  const res = await fetch(ESPN_SCOREBOARD_URL, {
    headers: { "User-Agent": "Mozilla/5.0 GSE-Context/1.0" },
    signal: AbortSignal.timeout(7000),
  });
  if (!res.ok) {
    throw new Error(`ESPN scoreboard HTTP ${res.status}`);
  }
  const json = (await res.json()) as {
    season?: { year?: number };
    week?: { number?: number };
    events?: Array<{
      id?: string;
      date?: string;
      competitions?: Array<{
        venue?: { fullName?: string; indoor?: boolean };
        status?: { type?: { name?: string } };
        competitors?: Array<{
          homeAway?: string;
          score?: string;
          team?: { abbreviation?: string };
        }>;
      }>;
    }>;
  };

  const statusCounts: Record<string, number> = {
    STATUS_SCHEDULED: 0,
    STATUS_IN_PROGRESS: 0,
    STATUS_FINAL: 0,
    OTHER: 0,
  };

  const games = (json.events ?? []).map((ev) => {
    const comp = ev.competitions?.[0];
    const home = comp?.competitors?.find((c) => c.homeAway === "home");
    const away = comp?.competitors?.find((c) => c.homeAway === "away");
    const homeAbbr = (home?.team?.abbreviation ?? "").toUpperCase();
    const awayAbbr = (away?.team?.abbreviation ?? "").toUpperCase();
    const st = comp?.status?.type?.name ?? "OTHER";
    if (st in statusCounts) {
      statusCounts[st] = (statusCounts[st] ?? 0) + 1;
    } else {
      statusCounts.OTHER = (statusCounts.OTHER ?? 0) + 1;
    }
    const indoor = Boolean(comp?.venue?.indoor);
    return {
      event_id: ev.id ?? "",
      matchup: `${awayAbbr}@${homeAbbr}`,
      home_team: homeAbbr,
      away_team: awayAbbr,
      kickoff_utc: ev.date ?? "",
      status: st,
      home_score: Number(home?.score ?? 0) || 0,
      away_score: Number(away?.score ?? 0) || 0,
      venue: comp?.venue?.fullName ?? "",
      indoor,
      roof: indoor ? "dome" : "outdoors",
      referee: {
        status: "HONEST_EMPTY_UNPOSTED_PREGAME",
        crew_name: null,
        delta_total_pts: 0,
        tempo_drag: 0,
      },
      weather: {
        indoor_neutral: indoor ? 1.0 : 0.0,
        passing_suppression_index: 0.0,
        expected_total_drop_pts: 0.0,
      },
      weather_source: indoor ? "indoor_short_circuit" : "espn_live_minimal",
    };
  });

  return {
    schema: "gse.live_context_snapshot.v1",
    generated_at_utc: new Date().toISOString(),
    ml_sidecar: {
      url: (process.env["GSE_ML_SERVICE_URL"]?.trim() || "https://gse-ml-service-z3nslqwvla-uc.a.run.app") + "/health",
      status: "live_fallback_mode",
      consensus_eligible: [],
    },
    scoreboard: {
      season: json.season?.year ?? 2026,
      week: json.week?.number ?? 0,
      game_count: games.length,
      status_counts: statusCounts,
      games,
    },
    injuries: {
      teams_tracked: 0,
      total_tracked_players: 0,
      counts_by_status: {},
      by_team: {},
    },
  };
}

function isSettledStatus(status: string | undefined): boolean {
  const s = (status ?? "").toUpperCase();
  return s.startsWith("STATUS_FINAL") || s === "STATUS_POSTPONED" || s === "STATUS_CANCELED";
}

/** True when a game has kicked off but the snapshot still shows it unsettled. */
function hasPastKickoffNonFinalGame(snapshot: RawContextSnapshot, nowMs: number): boolean {
  return (snapshot.scoreboard?.games ?? []).some((g) => {
    const kickoff = g.kickoff_utc ? Date.parse(g.kickoff_utc) : NaN;
    return Number.isFinite(kickoff) && kickoff <= nowMs && !isSettledStatus(g.status);
  });
}

/** Take status and scores from the live scoreboard, everything else from disk. */
function overlayLiveGameStatus(disk: RawContextSnapshot, live: RawContextSnapshot): RawContextSnapshot {
  const liveById = new Map((live.scoreboard?.games ?? []).map((g) => [g.event_id ?? "", g]));
  const games = (disk.scoreboard?.games ?? []).map((g) => {
    const lg = g.event_id ? liveById.get(g.event_id) : undefined;
    return lg
      ? { ...g, status: lg.status, home_score: lg.home_score, away_score: lg.away_score }
      : g;
  });
  const statusCounts: Record<string, number> = {
    STATUS_SCHEDULED: 0,
    STATUS_IN_PROGRESS: 0,
    STATUS_FINAL: 0,
    OTHER: 0,
  };
  for (const g of games) {
    const st = g.status ?? "OTHER";
    if (st in statusCounts) statusCounts[st] = (statusCounts[st] ?? 0) + 1;
    else statusCounts.OTHER = (statusCounts.OTHER ?? 0) + 1;
  }
  return {
    ...disk,
    scoreboard: { ...disk.scoreboard, status_counts: statusCounts, games },
  };
}

async function loadContextSnapshot(): Promise<{ source: string; snapshot: RawContextSnapshot }> {
  const now = Date.now();
  if (cachedContext && cachedContext.expiresAt > now) {
    return { source: cachedContext.source, snapshot: cachedContext.snapshot };
  }

  const disk = readDiskContextSnapshot();
  if (disk) {
    const ts = disk.generated_at_utc ? Date.parse(disk.generated_at_utc) : NaN;
    if (Number.isFinite(ts) && now - ts < STALE_DISK_MS) {
      if (!hasPastKickoffNonFinalGame(disk, now)) {
        cachedContext = { expiresAt: now + MEMORY_CACHE_TTL_MS, source: "disk_snapshot", snapshot: disk };
        return { source: "disk_snapshot", snapshot: disk };
      }
      // Fresh file, stale game states: keep the snapshot's referee, weather and
      // injury context but take status and scores from ESPN.
      try {
        const live = await fetchEspnLiveFallback();
        const merged = overlayLiveGameStatus(disk, live);
        cachedContext = { expiresAt: now + MEMORY_CACHE_TTL_MS, source: "disk_snapshot_live_status", snapshot: merged };
        return { source: "disk_snapshot_live_status", snapshot: merged };
      } catch {
        cachedContext = { expiresAt: now + MEMORY_CACHE_TTL_MS, source: "disk_snapshot", snapshot: disk };
        return { source: "disk_snapshot", snapshot: disk };
      }
    }
  }

  try {
    const live = await fetchEspnLiveFallback();
    cachedContext = { expiresAt: now + MEMORY_CACHE_TTL_MS, source: "espn_live_fallback", snapshot: live };
    return { source: "espn_live_fallback", snapshot: live };
  } catch {
    if (disk) {
      cachedContext = { expiresAt: now + MEMORY_CACHE_TTL_MS, source: "disk_snapshot_stale_fallback", snapshot: disk };
      return { source: "disk_snapshot_stale_fallback", snapshot: disk };
    }
    const empty: RawContextSnapshot = {
      schema: "gse.live_context_snapshot.v1",
      generated_at_utc: new Date().toISOString(),
      ml_sidecar: { status: "unavailable", consensus_eligible: [] },
      scoreboard: { season: 2026, week: 0, game_count: 0, status_counts: {}, games: [] },
      injuries: { teams_tracked: 0, total_tracked_players: 0, counts_by_status: {}, by_team: {} },
    };
    return { source: "unavailable", snapshot: empty };
  }
}

export async function GET(request: NextRequest): Promise<NextResponse> {
  const teamParam = request.nextUrl?.searchParams?.get("team")?.trim().toUpperCase() ?? "";
  const { source, snapshot } = await loadContextSnapshot();
  const sb = snapshot.scoreboard ?? {};
  const allGames = sb.games ?? [];
  const filteredGames = teamParam
    ? allGames.filter(
        (g) =>
          (g.home_team ?? "").toUpperCase() === teamParam ||
          (g.away_team ?? "").toUpperCase() === teamParam,
      )
    : allGames;

  const byTeam = snapshot.injuries?.by_team ?? {};
  const topTeams = Object.entries(byTeam)
    .map(([team, entries]) => ({ team, count: entries.length }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 8);

  const mlRaw = snapshot.ml_sidecar ?? {};

  return NextResponse.json(
    {
      ok: true,
      source,
      schema: snapshot.schema ?? "gse.live_context_snapshot.v1",
      generatedAtUtc: snapshot.generated_at_utc ?? new Date().toISOString(),
      teamFilter: teamParam || null,
      mlSidecar: {
        status: mlRaw.status ?? "unknown",
        consensusEligible: mlRaw.consensus_eligible ?? [],
      },
      scoreboard: {
        season: sb.season ?? 2026,
        week: sb.week ?? 0,
        gameCount: filteredGames.length,
        totalSlateGames: sb.game_count ?? allGames.length,
        statusCounts: sb.status_counts ?? {},
        games: filteredGames,
      },
      injuries: teamParam
        ? {
            teamsTracked: snapshot.injuries?.teams_tracked ?? Object.keys(byTeam).length,
            totalTrackedPlayers: snapshot.injuries?.total_tracked_players ?? 0,
            countsByStatus: snapshot.injuries?.counts_by_status ?? {},
            team: teamParam,
            teamRoster: byTeam[teamParam] ?? [],
          }
        : {
            teamsTracked: snapshot.injuries?.teams_tracked ?? Object.keys(byTeam).length,
            totalTrackedPlayers: snapshot.injuries?.total_tracked_players ?? 0,
            countsByStatus: snapshot.injuries?.counts_by_status ?? {},
            topTeams,
          },
    },
    {
      status: 200,
      headers: {
        "Cache-Control": "no-store, max-age=0",
      },
    },
  );
}
