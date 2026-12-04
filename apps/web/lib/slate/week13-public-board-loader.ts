import type { PublicWeek12Board, PublicWeek12Game } from "./week12-public-board-loader";
import week13Snapshot from "./week13-public-injuries-snapshot.json";

interface RawWeek13SnapshotGame {
  readonly matchup?: unknown;
  readonly away_team?: unknown;
  readonly home_team?: unknown;
  readonly commence_time_utc?: unknown;
  readonly weekday?: unknown;
  readonly roof?: unknown;
  readonly environment?: unknown;
  readonly temp_f?: unknown;
  readonly wind_mph?: unknown;
  readonly injuries?: unknown;
}

interface RawWeek13Snapshot {
  readonly generated_at_utc?: unknown;
  readonly games?: readonly RawWeek13SnapshotGame[];
}

function asNullableNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function normalizeInjuries(value: unknown): Readonly<Record<string, readonly string[]>> {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return {};
  }
  const out: Record<string, readonly string[]> = {};
  for (const [team, entries] of Object.entries(value as Record<string, unknown>)) {
    if (!Array.isArray(entries)) continue;
    out[team] = entries.filter((item): item is string => typeof item === "string");
  }
  return out;
}

/**
 * Loads the tracked Week 13 Sunday/SNF/MNF public injury & venue weather snapshot
 * from static JSON bundled with the web app.
 */
export function loadPublicWeek13Board(): PublicWeek12Board {
  const raw = week13Snapshot as unknown as RawWeek13Snapshot;
  const rawGames = Array.isArray(raw.games) ? raw.games : [];
  const games: PublicWeek12Game[] = rawGames.map((g) => ({
    matchup: typeof g.matchup === "string" ? g.matchup : "",
    awayTeam: typeof g.away_team === "string" ? g.away_team : "",
    homeTeam: typeof g.home_team === "string" ? g.home_team : "",
    commenceTimeUtc: typeof g.commence_time_utc === "string" ? g.commence_time_utc : "",
    weekday: typeof g.weekday === "string" ? g.weekday : "",
    roof: typeof g.roof === "string" ? g.roof : "outdoor",
    environment: typeof g.environment === "string" ? g.environment : "outdoor",
    marketHomeSpread: null,
    marketTotal: null,
    tempF: asNullableNumber(g.temp_f),
    windMph: asNullableNumber(g.wind_mph),
    injuries: normalizeInjuries(g.injuries),
  }));

  return {
    generatedAtUtc: typeof raw.generated_at_utc === "string" ? raw.generated_at_utc : null,
    games,
  };
}
