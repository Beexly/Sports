export interface NflVenue {
  readonly team: string;
  readonly stadium: string;
  readonly lat: number;
  readonly lon: number;
}

/** Outdoor / open-air NFL venues matching lib/weather/game-weather.ts (TB explicitly outdoor). */
export const OUTDOOR_NFL_VENUES: readonly NflVenue[] = [
  { team: "GB", stadium: "Lambeau Field", lat: 44.5013, lon: -88.0622 },
  { team: "CHI", stadium: "Soldier Field", lat: 41.8623, lon: -87.6167 },
  { team: "BUF", stadium: "Highmark Stadium", lat: 42.7738, lon: -78.787 },
  { team: "NE", stadium: "Gillette Stadium", lat: 42.0909, lon: -71.2643 },
  { team: "CLE", stadium: "Huntington Bank Field", lat: 41.5061, lon: -81.6995 },
  { team: "PIT", stadium: "Acrisure Stadium", lat: 40.4468, lon: -80.0158 },
  { team: "CIN", stadium: "Paycor Stadium", lat: 39.0954, lon: -84.516 },
  { team: "KC", stadium: "Arrowhead Stadium", lat: 39.0489, lon: -94.4839 },
  { team: "DEN", stadium: "Empower Field", lat: 39.7439, lon: -105.02 },
  { team: "PHI", stadium: "Lincoln Financial Field", lat: 39.9008, lon: -75.1675 },
  { team: "NYJ/NYG", stadium: "MetLife Stadium", lat: 40.8135, lon: -74.0745 },
  { team: "WAS", stadium: "Northwest Stadium", lat: 38.9077, lon: -76.8645 },
  { team: "BAL", stadium: "M&T Bank Stadium", lat: 39.278, lon: -76.6227 },
  { team: "SEA", stadium: "Lumen Field", lat: 47.5952, lon: -122.3316 },
  { team: "MIA", stadium: "Hard Rock Stadium", lat: 25.958, lon: -80.2389 },
  { team: "TB", stadium: "Raymond James Stadium", lat: 27.9759, lon: -82.5033 },
  { team: "CAR", stadium: "Bank of America Stadium", lat: 35.2258, lon: -80.8528 },
  { team: "JAX", stadium: "EverBank Stadium", lat: 30.3239, lon: -81.6373 },
  { team: "TEN", stadium: "Nissan Stadium", lat: 36.1665, lon: -86.7713 },
  { team: "SF", stadium: "Levi's Stadium", lat: 37.403, lon: -121.9698 },
];

export interface WeatherEnsembleQuantiles {
  readonly p10: number;
  readonly p50: number;
  readonly p90: number;
}

export interface StadiumWeatherEnsemble {
  readonly team: string;
  readonly stadium: string;
  readonly isDome: false;
  readonly provider: "weathernext3" | "earth2studio" | "nws";
  readonly resolutionKm: number;
  readonly windMph: WeatherEnsembleQuantiles;
  readonly gustMph: WeatherEnsembleQuantiles;
  readonly precipPct: WeatherEnsembleQuantiles;
  readonly tempF: WeatherEnsembleQuantiles;
}

export type WeatherFetcher = (url: string, init?: RequestInit) => Promise<Response>;

function linearQuantile(sorted: readonly number[], q: number): number {
  if (sorted.length === 1) {
    return sorted[0] ?? 0;
  }
  const pos = q * (sorted.length - 1);
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  const loVal = sorted[lo] ?? 0;
  const hiVal = sorted[hi] ?? loVal;
  const val = loVal + (pos - lo) * (hiVal - loVal);
  return Number(val.toFixed(3));
}

function quantiles(values: readonly number[]): WeatherEnsembleQuantiles {
  const arr = [...values].sort((a, b) => a - b);
  if (arr.length === 0) {
    throw new Error("Ensemble values cannot be empty");
  }
  return {
    p10: linearQuantile(arr, 0.1),
    p50: linearQuantile(arr, 0.5),
    p90: linearQuantile(arr, 0.9),
  };
}

export function findOutdoorVenue(team: string): NflVenue {
  const upper = team.toUpperCase();
  const match = OUTDOOR_NFL_VENUES.find(
    (v) => v.team === upper || v.team.split("/").includes(upper),
  );
  if (!match) {
    throw new Error(`Venue for team ${upper} is not registered as outdoor`);
  }
  return match;
}

export async function fetchWeatherNext3Hourly(
  lat: number,
  lon: number,
  apiKey = process.env.GOOGLE_WEATHER_API_KEY,
  fetcher: WeatherFetcher = fetch,
): Promise<Omit<StadiumWeatherEnsemble, "team" | "stadium" | "isDome">> {
  if (!apiKey) {
    throw new Error("Missing GOOGLE_WEATHER_API_KEY for WeatherNext 3 forecast");
  }
  const url = `https://weather.googleapis.com/v1/forecast/hours:lookup?location.latitude=${lat}&location.longitude=${lon}&hours=24&key=${encodeURIComponent(apiKey)}`;
  const res = await fetcher(url, { headers: { Accept: "application/json" } });
  if (!res.ok) {
    throw new Error(`WeatherNext 3 HTTP ${res.status}`);
  }
  const raw = (await res.json()) as {
    forecastHours?: Array<{
      wind?: { speed?: { value?: number }; gust?: { value?: number } };
      precipitation?: { probability?: { percent?: number } };
      temperature?: { degrees?: number };
    }>;
  };
  const hours = raw.forecastHours ?? [];
  if (hours.length === 0) {
    throw new Error("Empty WeatherNext 3 forecastHours");
  }
  const winds = hours.map((h) => Number(h.wind?.speed?.value ?? 0));
  const gusts = hours.map((h, i) => Number(h.wind?.gust?.value ?? winds[i]));
  const precip = hours.map((h) => Number(h.precipitation?.probability?.percent ?? 0));
  const temps = hours.map((h) => Number(h.temperature?.degrees ?? 65));
  return {
    provider: "weathernext3",
    resolutionKm: 5,
    windMph: quantiles(winds),
    gustMph: quantiles(gusts),
    precipPct: quantiles(precip),
    tempF: quantiles(temps),
  };
}

export async function fetchEarth2StudioHourly(
  lat: number,
  lon: number,
  endpointUrl = process.env.EARTH2STUDIO_ENDPOINT_URL,
  fetcher: WeatherFetcher = fetch,
): Promise<Omit<StadiumWeatherEnsemble, "team" | "stadium" | "isDome">> {
  if (!endpointUrl) {
    throw new Error("Missing EARTH2STUDIO_ENDPOINT_URL");
  }
  const url = `${endpointUrl.replace(/\/$/, "")}/ensemble?lat=${lat}&lon=${lon}`;
  const res = await fetcher(url, { headers: { Accept: "application/json" } });
  if (!res.ok) {
    throw new Error(`Earth2Studio HTTP ${res.status}`);
  }
  const raw = (await res.json()) as {
    members?: Array<{ windMph: number; gustMph: number; precipPct: number; tempF: number }>;
  };
  const members = raw.members ?? [];
  if (members.length === 0) {
    throw new Error("Empty Earth2Studio ensemble members");
  }
  return {
    provider: "earth2studio",
    resolutionKm: 5,
    windMph: quantiles(members.map((m) => m.windMph)),
    gustMph: quantiles(members.map((m) => m.gustMph)),
    precipPct: quantiles(members.map((m) => m.precipPct)),
    tempF: quantiles(members.map((m) => m.tempF)),
  };
}

export async function fetchNwsHourlyFallback(
  lat: number,
  lon: number,
  fetcher: WeatherFetcher = fetch,
): Promise<Omit<StadiumWeatherEnsemble, "team" | "stadium" | "isDome">> {
  const headers = {
    Accept: "application/geo+json",
    "User-Agent": "GalaxySportsEdge/1.0 (https://galaxysportsedge.com)",
  };
  const ptRes = await fetcher(`https://api.weather.gov/points/${lat.toFixed(4)},${lon.toFixed(4)}`, { headers });
  if (!ptRes.ok) {
    throw new Error(`NWS points HTTP ${ptRes.status}`);
  }
  const ptJson = (await ptRes.json()) as { properties?: { forecastHourly?: string } };
  const forecastUrl = ptJson.properties?.forecastHourly;
  if (!forecastUrl) {
    throw new Error("NWS missing forecastHourly");
  }
  const fcRes = await fetcher(forecastUrl, { headers });
  if (!fcRes.ok) {
    throw new Error(`NWS forecast HTTP ${fcRes.status}`);
  }
  const fcJson = (await fcRes.json()) as {
    properties?: {
      periods?: Array<{ windSpeed?: string; temperature?: number; probabilityOfPrecipitation?: { value?: number | null } }>;
    };
  };
  const periods = (fcJson.properties?.periods ?? []).slice(0, 12);
  if (periods.length === 0) {
    throw new Error("Empty NWS periods");
  }
  const winds = periods.map((p) => Number.parseFloat(String(p.windSpeed ?? "0")) || 0);
  return {
    provider: "nws",
    resolutionKm: 2.5,
    windMph: quantiles(winds),
    gustMph: quantiles(winds.map((w) => w * 1.25)),
    precipPct: quantiles(periods.map((p) => Number(p.probabilityOfPrecipitation?.value ?? 0))),
    tempF: quantiles(periods.map((p) => Number(p.temperature ?? 65))),
  };
}

export async function getStadiumWeatherEnsemble(
  team: string,
  fetcher: WeatherFetcher = fetch,
): Promise<StadiumWeatherEnsemble> {
  const venue = findOutdoorVenue(team);
  const errors: string[] = [];
  for (const fn of [
    () => fetchWeatherNext3Hourly(venue.lat, venue.lon, process.env.GOOGLE_WEATHER_API_KEY, fetcher),
    () => fetchEarth2StudioHourly(venue.lat, venue.lon, process.env.EARTH2STUDIO_ENDPOINT_URL, fetcher),
    () => fetchNwsHourlyFallback(venue.lat, venue.lon, fetcher),
  ]) {
    try {
      const result = await fn();
      return {
        team: team.toUpperCase(),
        stadium: venue.stadium,
        isDome: false,
        ...result,
      };
    } catch (err) {
      errors.push(err instanceof Error ? err.message : String(err));
    }
  }
  throw new Error(`All stadium weather providers failed for ${team}: ${errors.join("; ")}`);
}
