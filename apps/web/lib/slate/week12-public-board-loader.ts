/**
 * Server-only paywall-safe reader for public Week 12 NFL Sunday + MNF board context.
 *
 * Reads ONLY public schedule, consensus market lines, stadium weather, and ESPN
 * injury designations from the Week 12 board snapshot. Every member-only card,
 * selection, probability, interval, projection, and prop evaluation is omitted
 * at parse time so nothing paywalled can ever cross into public pages.
 */

import fs from "node:fs";
import path from "node:path";

export interface PublicWeek12Game {
  readonly matchup: string;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly commenceTimeUtc: string;
  readonly weekday: string;
  readonly roof: string;
  readonly environment: string;
  readonly marketHomeSpread: number | null;
  readonly marketTotal: number | null;
  readonly tempF: number | null;
  readonly windMph: number | null;
  readonly injuries: Readonly<Record<string, readonly string[]>>;
}

export interface PublicWeek12Board {
  readonly generatedAtUtc: string | null;
  readonly games: readonly PublicWeek12Game[];
}

const SNAPSHOT_FILENAME = "week12_sunday_calibrated_sniper_card_2026_11_29.json";

function finiteNumberOrNull(val: unknown): number | null {
  return typeof val === "number" && Number.isFinite(val) ? val : null;
}

function sanitizeInjuries(raw: unknown): Readonly<Record<string, readonly string[]>> {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return {};
  }
  const out: Record<string, readonly string[]> = {};
  for (const [team, entries] of Object.entries(raw as Record<string, unknown>)) {
    if (typeof team !== "string" || !team.trim() || !Array.isArray(entries)) continue;
    const cleaned = entries
      .filter((item): item is string => typeof item === "string" && item.trim().length > 0)
      .map((item) => item.trim());
    out[team.trim().toUpperCase()] = cleaned;
  }
  return out;
}

function parsePublicGame(raw: unknown): PublicWeek12Game | null {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return null;
  }
  const g = raw as Record<string, unknown>;
  const matchup = typeof g.matchup === "string" ? g.matchup.trim() : "";
  if (!matchup) return null;

  const [rawAway = "", rawHome = ""] = matchup.split("@");
  const awayTeam = rawAway.trim().toUpperCase();
  const homeTeam = rawHome.trim().toUpperCase();

  const homeSpreadFav = finiteNumberOrNull(g.market_home_spread_fav);
  const marketHomeSpread =
    homeSpreadFav === null ? null : homeSpreadFav === 0 ? 0 : -homeSpreadFav;

  const weatherObj =
    g.weather && typeof g.weather === "object" && !Array.isArray(g.weather)
      ? (g.weather as Record<string, unknown>)
      : null;

  const tempF = finiteNumberOrNull(weatherObj?.temp_f ?? g.temp_f);
  const windMph = finiteNumberOrNull(weatherObj?.wind_mph ?? g.wind_mph);

  return {
    matchup,
    awayTeam,
    homeTeam,
    commenceTimeUtc: typeof g.commence_time_utc === "string" ? g.commence_time_utc : "",
    weekday: typeof g.weekday === "string" ? g.weekday : "",
    roof: typeof g.roof === "string" ? g.roof : "",
    environment: typeof g.environment === "string" ? g.environment : "",
    marketHomeSpread,
    marketTotal: finiteNumberOrNull(g.market_total),
    tempF,
    windMph,
    injuries: sanitizeInjuries(g.injuries),
  };
}

export function loadPublicWeek12Board(): PublicWeek12Board {
  const candidates = [
    path.resolve(process.cwd(), "data", "engine", SNAPSHOT_FILENAME),
    path.resolve(process.cwd(), "..", "..", "data", "engine", SNAPSHOT_FILENAME),
  ];

  for (const filePath of candidates) {
    try {
      if (!fs.existsSync(filePath)) continue;
      const parsed = JSON.parse(fs.readFileSync(filePath, "utf-8")) as Record<string, unknown>;
      const generatedAtUtc =
        typeof parsed.generated_at_utc === "string" ? parsed.generated_at_utc : null;
      const rawGames = Array.isArray(parsed.games) ? parsed.games : [];
      const games = rawGames
        .map(parsePublicGame)
        .filter((item): item is PublicWeek12Game => item !== null)
        .sort((a, b) => a.commenceTimeUtc.localeCompare(b.commenceTimeUtc));
      return { generatedAtUtc, games };
    } catch {
      return { generatedAtUtc: null, games: [] };
    }
  }

  return { generatedAtUtc: null, games: [] };
}
