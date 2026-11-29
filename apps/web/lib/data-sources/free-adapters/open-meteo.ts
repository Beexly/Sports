/**
 * Open-Meteo weather adapter — FREE, no key, open license (CC-BY 4.0).
 *
 * Game-time weather is a free quality input for totals/passing models. Schema verified
 * live against https://api.open-meteo.com/v1/forecast (hourly arrays + units). The
 * parser is pure and tested against a captured fixture; the fetch wrapper is a thin shell.
 *
 * Rights: data is CC-BY (commercial OK with attribution); the hosted free API tier is
 * non-commercial/fair-use, so production should self-host the open data or use the
 * commercial tier. Attribution is required on any derived output.
 */

export const OPEN_METEO_ATTRIBUTION = "Weather data by Open-Meteo.com (CC-BY-4.0)";
export const NWS_FALLBACK_ATTRIBUTION =
  "Weather data via NOAA/NWS api.weather.gov (Public Domain fallback for Open-Meteo 429)";
export const NWS_USER_AGENT = "GalaxySportsEdge-FreeIngest/1.0 (ops@galaxysportsedge.com)";

const HOURLY_VARS = [
  "temperature_2m",
  "wind_speed_10m",
  "wind_gusts_10m",
  "precipitation",
  "precipitation_probability",
  "relative_humidity_2m",
] as const;

export type HourlyWeather = {
  readonly time: string; // ISO 8601 (local to the requested timezone)
  readonly temperatureC: number | null;
  readonly windSpeedKmh: number | null;
  readonly windGustsKmh: number | null;
  readonly precipitationMm: number | null;
  readonly precipitationProbability: number | null;
  readonly relativeHumidity: number | null;
};

export type WeatherResult = {
  readonly sourceId: "open-meteo";
  readonly latitude: number;
  readonly longitude: number;
  readonly timezone: string;
  readonly hourly: readonly HourlyWeather[];
  readonly attribution: string;
};

type OpenMeteoResponse = {
  latitude?: number;
  longitude?: number;
  timezone?: string;
  hourly?: {
    time?: string[];
    temperature_2m?: number[];
    wind_speed_10m?: number[];
    wind_gusts_10m?: number[];
    precipitation?: number[];
    precipitation_probability?: number[];
    relative_humidity_2m?: number[];
  };
};

export type NwsPointsResponse = {
  readonly properties?: {
    readonly forecastHourly?: string;
    readonly timeZone?: string;
  };
};

export type NwsHourlyPeriod = {
  readonly startTime?: string;
  readonly temperature?: number | null;
  readonly temperatureUnit?: string;
  readonly windSpeed?: string | null;
  readonly windGust?: string | null;
  readonly probabilityOfPrecipitation?: { readonly value?: number | null } | null;
  readonly relativeHumidity?: { readonly value?: number | null } | null;
};

export type NwsHourlyResponse = {
  readonly properties?: {
    readonly periods?: readonly NwsHourlyPeriod[];
  };
};

export type NwsParseMeta = {
  readonly latitude?: number;
  readonly longitude?: number;
  readonly timezone?: string;
  readonly forecastDays?: number;
};

function at(arr: number[] | undefined, i: number): number | null {
  const v = arr?.[i];
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

function round1(value: number): number {
  return Math.round(value * 10) / 10;
}

function parseNwsTemperatureC(temp: number | null | undefined, unit: string | undefined): number | null {
  if (typeof temp !== "number" || !Number.isFinite(temp)) return null;
  const normalizedUnit = (unit ?? "F").trim().toUpperCase();
  if (normalizedUnit === "C" || normalizedUnit.endsWith("DEGC")) {
    return round1(temp);
  }
  return round1(((temp - 32) * 5) / 9);
}

function parseNwsWindSpeedKmh(raw: string | null | undefined): number | null {
  if (typeof raw !== "string") return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;
  const nums = [...trimmed.matchAll(/(\d+(?:\.\d+)?)/g)].map((m) => Number(m[1])).filter(Number.isFinite);
  if (nums.length === 0) return null;
  const value = Math.max(...nums);
  if (/\b(?:km\/h|kmh|kph)\b/i.test(trimmed)) return round1(value);
  if (/\b(?:kt|kts|knots?)\b/i.test(trimmed)) return round1(value * 1.852);
  if (/\bm\/s\b/i.test(trimmed)) return round1(value * 3.6);
  return round1(value * 1.609344);
}

/** Pure parser — maps NOAA/NWS forecastHourly periods into WeatherResult. */
export function parseNwsHourlyToWeatherResult(json: NwsHourlyResponse, meta: NwsParseMeta = {}): WeatherResult {
  const rawPeriods = Array.isArray(json.properties?.periods) ? json.properties.periods : [];
  const validPeriods = rawPeriods.filter(
    (p): p is NwsHourlyPeriod & { readonly startTime: string } =>
      typeof p?.startTime === "string" && p.startTime.length > 0,
  );
  const maxHours =
    typeof meta.forecastDays === "number" && Number.isFinite(meta.forecastDays) && meta.forecastDays > 0
      ? Math.max(1, Math.round(meta.forecastDays * 24))
      : validPeriods.length;
  const sliced = validPeriods.slice(0, maxHours);

  const hourly: HourlyWeather[] = sliced.map((p) => {
    const pop = p.probabilityOfPrecipitation?.value;
    const rh = p.relativeHumidity?.value;
    return {
      time: p.startTime,
      temperatureC: parseNwsTemperatureC(p.temperature, p.temperatureUnit),
      windSpeedKmh: parseNwsWindSpeedKmh(p.windSpeed),
      windGustsKmh: parseNwsWindSpeedKmh(p.windGust),
      precipitationMm: null,
      precipitationProbability: typeof pop === "number" && Number.isFinite(pop) ? pop : null,
      relativeHumidity: typeof rh === "number" && Number.isFinite(rh) ? rh : null,
    };
  });

  return {
    sourceId: "open-meteo",
    latitude: meta.latitude ?? 0,
    longitude: meta.longitude ?? 0,
    timezone: meta.timezone ?? "UTC",
    hourly,
    attribution: NWS_FALLBACK_ATTRIBUTION,
  };
}

/** Pure parser — verified against the live Open-Meteo schema. */
export function parseOpenMeteo(json: OpenMeteoResponse): WeatherResult {
  const h = json.hourly ?? {};
  const times = Array.isArray(h.time) ? h.time : [];
  const hourly: HourlyWeather[] = times.map((time, i) => ({
    time,
    temperatureC: at(h.temperature_2m, i),
    windSpeedKmh: at(h.wind_speed_10m, i),
    windGustsKmh: at(h.wind_gusts_10m, i),
    precipitationMm: at(h.precipitation, i),
    precipitationProbability: at(h.precipitation_probability, i),
    relativeHumidity: at(h.relative_humidity_2m, i),
  }));

  return {
    sourceId: "open-meteo",
    latitude: json.latitude ?? 0,
    longitude: json.longitude ?? 0,
    timezone: json.timezone ?? "UTC",
    hourly,
    attribution: OPEN_METEO_ATTRIBUTION,
  };
}

export function openMeteoUrl(latitude: number, longitude: number, opts: { forecastDays?: number; timezone?: string } = {}): string {
  const params = new URLSearchParams({
    latitude: String(latitude),
    longitude: String(longitude),
    hourly: HOURLY_VARS.join(","),
    forecast_days: String(opts.forecastDays ?? 3),
    timezone: opts.timezone ?? "auto",
  });
  return `https://api.open-meteo.com/v1/forecast?${params.toString()}`;
}

/** Pick the hourly entry closest to a kickoff time (ISO). */
export function weatherAtKickoff(result: WeatherResult, kickoffIso: string): HourlyWeather | null {
  const target = Date.parse(kickoffIso);
  if (Number.isNaN(target) || result.hourly.length === 0) return null;
  let best: HourlyWeather | null = null;
  let bestDelta = Infinity;
  for (const h of result.hourly) {
    const delta = Math.abs(Date.parse(h.time) - target);
    if (Number.isFinite(delta) && delta < bestDelta) {
      bestDelta = delta;
      best = h;
    }
  }
  return best;
}

export type FetchOptions = { readonly fetchImpl?: typeof fetch; readonly timeoutMs?: number; readonly forecastDays?: number };

function isRetryableMeteoStatus(status: number): boolean {
  return status === 429 || (status >= 500 && status <= 599);
}

async function fetchWithTimeout(url: string, timeoutMs: number, init: RequestInit = {}): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function fetchNwsWeatherFallback(
  latitude: number,
  longitude: number,
  timeoutMs: number,
  forecastDays: number | undefined,
  triggerStatus: number,
): Promise<WeatherResult> {
  const nwsHeaders: HeadersInit = {
    "User-Agent": NWS_USER_AGENT,
    Accept: "application/geo+json",
  };
  const pointsUrl = `https://api.weather.gov/points/${latitude.toFixed(4)},${longitude.toFixed(4)}`;
  const pointsRes = await fetchWithTimeout(pointsUrl, timeoutMs, { headers: nwsHeaders });
  if (!pointsRes.ok) {
    throw new Error(`Open-Meteo HTTP ${triggerStatus} (NWS fallback points HTTP ${pointsRes.status})`);
  }
  const pointsJson = (await pointsRes.json()) as NwsPointsResponse;
  const hourlyUrl = pointsJson.properties?.forecastHourly;
  if (!hourlyUrl || !hourlyUrl.startsWith("https://api.weather.gov/")) {
    throw new Error(`Open-Meteo HTTP ${triggerStatus} (NWS fallback missing forecastHourly URL)`);
  }
  const hourlyRes = await fetchWithTimeout(hourlyUrl, timeoutMs, { headers: nwsHeaders });
  if (!hourlyRes.ok) {
    throw new Error(`Open-Meteo HTTP ${triggerStatus} (NWS fallback hourly HTTP ${hourlyRes.status})`);
  }
  const hourlyJson = (await hourlyRes.json()) as NwsHourlyResponse;
  const parsed = parseNwsHourlyToWeatherResult(hourlyJson, {
    latitude,
    longitude,
    timezone: pointsJson.properties?.timeZone ?? "UTC",
    forecastDays,
  });
  if (parsed.hourly.length === 0) {
    throw new Error(`Open-Meteo HTTP ${triggerStatus} (NWS fallback returned 0 hourly periods)`);
  }
  return parsed;
}

export async function fetchWeather(
  latitude: number,
  longitude: number,
  opts: FetchOptions = {},
): Promise<WeatherResult> {
  const timeoutMs = opts.timeoutMs ?? 12000;
  const url = openMeteoUrl(latitude, longitude, { forecastDays: opts.forecastDays });

  if (opts.fetchImpl) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const res = await opts.fetchImpl(url, {
        signal: controller.signal,
      });
      if (!res.ok) throw new Error(`Open-Meteo HTTP ${res.status}`);
      const json = (await res.json()) as OpenMeteoResponse;
      return parseOpenMeteo(json);
    } finally {
      clearTimeout(timer);
    }
  }

  let res = await fetchWithTimeout(url, timeoutMs);
  if (res.ok) {
    const json = (await res.json()) as OpenMeteoResponse;
    return parseOpenMeteo(json);
  }
  if (!isRetryableMeteoStatus(res.status)) {
    throw new Error(`Open-Meteo HTTP ${res.status}`);
  }

  await new Promise((resolve) => setTimeout(resolve, 400));
  res = await fetchWithTimeout(url, timeoutMs);
  if (res.ok) {
    const json = (await res.json()) as OpenMeteoResponse;
    return parseOpenMeteo(json);
  }
  if (!isRetryableMeteoStatus(res.status)) {
    throw new Error(`Open-Meteo HTTP ${res.status}`);
  }

  return fetchNwsWeatherFallback(latitude, longitude, timeoutMs, opts.forecastDays, res.status);
}
