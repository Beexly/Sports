// Typed nflverse / nfelodcm / FTNData crosswalk & keyless fallback route registry.
// /ev-only sportsbook endpoints must never leak into model training priors.

export interface PlayerCrosswalkRecord {
  gsisId: string;
  ftnId?: string;
  sportradarId?: string;
  espnId?: string;
  sleeperId?: string;
  fullName: string;
  position: string;
  team: string;
}

export interface DatasetFreshnessSLA {
  dataset: string;
  loader: 'nfelodcm' | 'nfl-data-api' | 'cfbfastR-cfb-data';
  maxAgeMinutes: number;
  lane: 'model' | 'ev';
}

export const DATASET_FRESHNESS_SLAS: DatasetFreshnessSLA[] = [
  { dataset: 'pbp', loader: 'nfelodcm', maxAgeMinutes: 60, lane: 'model' },
  { dataset: 'rosters', loader: 'nfelodcm', maxAgeMinutes: 180, lane: 'model' },
  { dataset: 'schedules', loader: 'nfl-data-api', maxAgeMinutes: 180, lane: 'model' },
  { dataset: 'cfb_pbp', loader: 'cfbfastR-cfb-data', maxAgeMinutes: 360, lane: 'model' },
];

export const KEYLESS_FALLBACK_ROUTES = {
  sleeperState: 'https://api.sleeper.app/v1/state/nfl',
  sleeperPlayers: 'https://api.sleeper.app/v1/players/nfl',
  kambiBetRiversNfl: 'https://eu-offering-api.kambicdn.com/offering/v2018/rsiusil/listView/american_football/nfl.json?lang=en_US&market=US',
  pinnacleGuestNfl: 'https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/matchups',
  espnScoreboard: 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard',
  openMeteoForecast: 'https://api.open-meteo.com/v1/forecast',
  openWeatherMap: 'https://api.openweathermap.org/data/2.5/weather',
} as const;

export function indexCrosswalkByGsis(
  records: PlayerCrosswalkRecord[],
): Map<string, PlayerCrosswalkRecord> {
  const index = new Map<string, PlayerCrosswalkRecord>();
  for (const rec of records) {
    if (rec.gsisId) index.set(rec.gsisId, rec);
  }
  return index;
}

export function buildFtnMatchingUrl(baseUrl: string, entity: 'players' | 'teams' | 'games'): string {
  return `${baseUrl.replace(/\/$/, '')}/api/_matching/${entity}`;
}
