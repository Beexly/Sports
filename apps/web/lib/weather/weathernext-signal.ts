/**
 * WeatherNext Gen 50-member ensemble signal spec, 32-stadium roof governance,
 * Layer-5 engine physics bridge, and multi-hour NWS window distribution loader.
 *
 * Google DeepMind WeatherNext Gen dataset:
 *   - Earth Engine: projects/gcp-public-data-weathernext/assets/126478713_1_0
 *   - Historic Zarr: gs://weathernext/126478713_1_0/zarr (CC BY 4.0)
 *   - Attribution required wherever data surfaces; experimental ensemble data
 *     (never present as an official forecast or warning source).
 */

import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";

export type RoofCategory = "OUTDOOR" | "DOME_CLOSED" | "RETRACTABLE";
export type RoofStatus =
  | "OUTDOOR"
  | "DOME_CLOSED"
  | "RETRACTABLE_CLOSED"
  | "RETRACTABLE_OPEN"
  | "RETRACTABLE_PENDING";

export interface StadiumRoofRegistryEntry {
  readonly team: string;
  readonly stadium: string;
  readonly roofCategory: RoofCategory;
  readonly lat: number;
  readonly lon: number;
}

export interface WeatherNextQuantiles {
  readonly p10: number;
  readonly p50: number;
  readonly p90: number;
}

export interface WeatherNextEnsembleMemberSample {
  readonly windMph: number;
  readonly gustMph?: number;
  readonly precipIn: number;
  readonly precipProb?: number;
  readonly tempF: number;
  readonly humidityPct: number;
}

export interface WeatherNextLayer5Adjustments {
  readonly weatherZeroedByRoof: boolean;
  readonly roofGateReason: string;
  readonly passEpaDelta: number;
  readonly expectedTotalPointsDelta: number;
  readonly fgMakeProbDeltaOver45Yd: number;
  readonly rushProeShift: number;
  readonly layer5WeatherFamilyDelta: number;
}

export interface WeatherNextEnsembleSignal {
  readonly team: string;
  readonly stadium: string;
  readonly roofCategory: RoofCategory;
  readonly roofStatus: RoofStatus;
  readonly forecastInitUtc: string;
  readonly source: "weathernext_gen_50m" | "nws_hourly_window";
  readonly memberCount: number;
  readonly windMeanMph: number;
  readonly windQuantilesMph: WeatherNextQuantiles;
  readonly ensembleSpreadMph: number;
  readonly pWindGte15: number;
  readonly pWindGte20: number;
  readonly precipProb: number;
  readonly expectedPrecipIn: number;
  readonly tempRangeF: WeatherNextQuantiles;
  readonly humidityPct: WeatherNextQuantiles;
  readonly layer5Adjustments: WeatherNextLayer5Adjustments;
}

export interface VerifiedWeatherNext50mSnapshot {
  readonly schema?: string;
  readonly dataset?: string;
  readonly verified?: boolean;
  readonly forecastInitUtc?: string;
  readonly memberCount?: number;
  readonly games?: ReadonlyArray<{
    readonly matchup: string;
    readonly awayTeam: string;
    readonly homeTeam: string;
    readonly kickoffUtc: string;
    readonly signal: WeatherNextEnsembleSignal;
  }>;
}

export interface Week13HistoricVerificationRow {
  readonly gameId: string;
  readonly matchup: string;
  readonly gameday: string;
  readonly stadium: string;
  readonly team: string;
  readonly roofStatus: RoofStatus;
  readonly forecastInitUtc: string;
  readonly observationStation: string;
  readonly signal: {
    readonly windMeanMph: number;
    readonly pWindGte15: number;
    readonly pWindGte20: number;
    readonly precipProb: number;
    readonly expectedPrecipIn: number;
    readonly tempRangeF: WeatherNextQuantiles;
    readonly humidityPct: WeatherNextQuantiles;
    readonly ensembleSpreadMph: number;
    readonly totalsDeltaPts: number;
    readonly passingEpaDelta: number;
    readonly kickingFg45Delta: number;
  };
  readonly observed: {
    readonly tempF: number | null;
    readonly windMph: number | null;
    readonly gustMph: number | null;
    readonly humidityPct: number | null;
    readonly precipIn: number | null;
    readonly shortSummary: string;
    readonly observedAtUtc: string;
    readonly finalScore: string;
  };
  readonly fairCrpsWindMph: number | null;
  readonly notes: string;
}

export interface Week13HistoricVerificationArtifact {
  readonly schema: string;
  readonly generatedAtUtc: string;
  readonly sourceAttribution: string;
  readonly rows: ReadonlyArray<Week13HistoricVerificationRow>;
}

export const WEATHERNEXT_ATTRIBUTION_TEXT =
  "Google DeepMind WeatherNext attribution: historic experimental data (>= 1h old) licensed under CC BY 4.0 (projects/gcp-public-data-weathernext/assets/126478713_1_0 & weathernext_3_0_0_0p1deg); real-time experimental forecasts (< 1h old and future) governed by the GDM Real-Time Weather Forecasting Experimental Data Terms of Use. Experimental ensemble meteorology - not an official forecast or warning source.";

export const ALL_32_STADIUM_ROOF_REGISTRY: readonly StadiumRoofRegistryEntry[] = [
  // 20 Outdoor stadiums
  { team: "BUF", stadium: "Highmark Stadium", roofCategory: "OUTDOOR", lat: 42.7738, lon: -78.787 },
  { team: "MIA", stadium: "Hard Rock Stadium", roofCategory: "OUTDOOR", lat: 25.958, lon: -80.2389 },
  { team: "NE", stadium: "Gillette Stadium", roofCategory: "OUTDOOR", lat: 42.0909, lon: -71.2643 },
  { team: "NYJ", stadium: "MetLife Stadium", roofCategory: "OUTDOOR", lat: 40.8135, lon: -74.0745 },
  { team: "NYG", stadium: "MetLife Stadium", roofCategory: "OUTDOOR", lat: 40.8135, lon: -74.0745 },
  { team: "BAL", stadium: "M&T Bank Stadium", roofCategory: "OUTDOOR", lat: 39.278, lon: -76.6227 },
  { team: "CIN", stadium: "Paycor Stadium", roofCategory: "OUTDOOR", lat: 39.0954, lon: -84.516 },
  { team: "CLE", stadium: "Huntington Bank Field", roofCategory: "OUTDOOR", lat: 41.5061, lon: -81.6995 },
  { team: "PIT", stadium: "Acrisure Stadium", roofCategory: "OUTDOOR", lat: 40.4468, lon: -80.0158 },
  { team: "JAX", stadium: "EverBank Stadium", roofCategory: "OUTDOOR", lat: 30.3239, lon: -81.6373 },
  { team: "TEN", stadium: "Nissan Stadium", roofCategory: "OUTDOOR", lat: 36.1665, lon: -86.7713 },
  { team: "DEN", stadium: "Empower Field", roofCategory: "OUTDOOR", lat: 39.7439, lon: -105.02 },
  { team: "KC", stadium: "Arrowhead Stadium", roofCategory: "OUTDOOR", lat: 39.0489, lon: -94.4839 },
  { team: "PHI", stadium: "Lincoln Financial Field", roofCategory: "OUTDOOR", lat: 39.9008, lon: -75.1675 },
  { team: "WAS", stadium: "Northwest Stadium", roofCategory: "OUTDOOR", lat: 38.9077, lon: -76.8645 },
  { team: "CHI", stadium: "Soldier Field", roofCategory: "OUTDOOR", lat: 41.8623, lon: -87.6167 },
  { team: "GB", stadium: "Lambeau Field", roofCategory: "OUTDOOR", lat: 44.5013, lon: -88.0622 },
  { team: "CAR", stadium: "Bank of America Stadium", roofCategory: "OUTDOOR", lat: 35.2258, lon: -80.8528 },
  { team: "TB", stadium: "Raymond James Stadium", roofCategory: "OUTDOOR", lat: 27.9759, lon: -82.5033 },
  { team: "SEA", stadium: "Lumen Field", roofCategory: "OUTDOOR", lat: 47.5952, lon: -122.3316 },
  { team: "SF", stadium: "Levi's Stadium", roofCategory: "OUTDOOR", lat: 37.403, lon: -121.9698 },
  // 5 Retractable roof stadiums (require game-day roof report)
  { team: "ARI", stadium: "State Farm Stadium", roofCategory: "RETRACTABLE", lat: 33.5276, lon: -112.2626 },
  { team: "ATL", stadium: "Mercedes-Benz Stadium", roofCategory: "RETRACTABLE", lat: 33.7554, lon: -84.4008 },
  { team: "DAL", stadium: "AT&T Stadium", roofCategory: "RETRACTABLE", lat: 32.7473, lon: -97.0945 },
  { team: "HOU", stadium: "NRG Stadium", roofCategory: "RETRACTABLE", lat: 29.6847, lon: -95.4107 },
  { team: "IND", stadium: "Lucas Oil Stadium", roofCategory: "RETRACTABLE", lat: 39.7601, lon: -86.1639 },
  // 6 Fixed domes / closed canopies (7 home teams)
  { team: "DET", stadium: "Ford Field", roofCategory: "DOME_CLOSED", lat: 42.34, lon: -83.0456 },
  { team: "MIN", stadium: "U.S. Bank Stadium", roofCategory: "DOME_CLOSED", lat: 44.9739, lon: -93.2581 },
  { team: "NO", stadium: "Caesars Superdome", roofCategory: "DOME_CLOSED", lat: 29.9511, lon: -90.0812 },
  { team: "LV", stadium: "Allegiant Stadium", roofCategory: "DOME_CLOSED", lat: 36.0909, lon: -115.1833 },
  { team: "LAR", stadium: "SoFi Stadium", roofCategory: "DOME_CLOSED", lat: 33.9535, lon: -118.339 },
  { team: "LAC", stadium: "SoFi Stadium", roofCategory: "DOME_CLOSED", lat: 33.9535, lon: -118.339 },
];

export function resolveStadiumRoofEntry(homeTeam: string): StadiumRoofRegistryEntry | null {
  const upper = homeTeam.trim().toUpperCase();
  return ALL_32_STADIUM_ROOF_REGISTRY.find((entry) => entry.team === upper) ?? null;
}

export function resolveEffectiveRoofStatus(
  roofCategory: RoofCategory,
  retractableReportStatus?: "OPEN" | "CLOSED" | "PENDING" | null,
): RoofStatus {
  if (roofCategory === "OUTDOOR") return "OUTDOOR";
  if (roofCategory === "DOME_CLOSED") return "DOME_CLOSED";
  if (retractableReportStatus === "OPEN") return "RETRACTABLE_OPEN";
  if (retractableReportStatus === "CLOSED") return "RETRACTABLE_CLOSED";
  return "RETRACTABLE_PENDING";
}

function round3(v: number): number {
  return Number(v.toFixed(3));
}

function round4(v: number): number {
  return Number(v.toFixed(4));
}

function linearQuantile(sorted: readonly number[], q: number): number {
  if (sorted.length === 0) return 0;
  if (sorted.length === 1) return round3(sorted[0] ?? 0);
  const pos = q * (sorted.length - 1);
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  const loVal = sorted[lo] ?? 0;
  const hiVal = sorted[hi] ?? loVal;
  return round3(loVal + (pos - lo) * (hiVal - loVal));
}

function computeQuantiles(values: readonly number[]): WeatherNextQuantiles {
  const sorted = [...values].sort((a, b) => a - b);
  return {
    p10: linearQuantile(sorted, 0.1),
    p50: linearQuantile(sorted, 0.5),
    p90: linearQuantile(sorted, 0.9),
  };
}

export function computeRoofGatedLayer5Adjustments(params: {
  readonly roofStatus: RoofStatus;
  readonly windMeanMph: number;
  readonly windP90Mph: number;
  readonly precipProb: number;
  readonly tempP10F: number;
  readonly ensembleSpreadMph: number;
}): WeatherNextLayer5Adjustments {
  if (params.roofStatus === "DOME_CLOSED") {
    return {
      weatherZeroedByRoof: true,
      roofGateReason: "DOME_CLOSED_WEATHER_ZEROED",
      passEpaDelta: 0,
      expectedTotalPointsDelta: 0,
      fgMakeProbDeltaOver45Yd: 0,
      rushProeShift: 0,
      layer5WeatherFamilyDelta: 0,
    };
  }
  if (params.roofStatus === "RETRACTABLE_CLOSED") {
    return {
      weatherZeroedByRoof: true,
      roofGateReason: "RETRACTABLE_ROOF_CLOSED_WEATHER_ZEROED",
      passEpaDelta: 0,
      expectedTotalPointsDelta: 0,
      fgMakeProbDeltaOver45Yd: 0,
      rushProeShift: 0,
      layer5WeatherFamilyDelta: 0,
    };
  }
  if (params.roofStatus === "RETRACTABLE_PENDING") {
    return {
      weatherZeroedByRoof: true,
      roofGateReason: "RETRACTABLE_ROOF_REPORT_PENDING_HELD_ZERO",
      passEpaDelta: 0,
      expectedTotalPointsDelta: 0,
      fgMakeProbDeltaOver45Yd: 0,
      rushProeShift: 0,
      layer5WeatherFamilyDelta: 0,
    };
  }

  const windMean = Math.max(0, params.windMeanMph);
  const windP90 = Math.max(windMean, params.windP90Mph);
  const precipProb = Math.max(0, Math.min(1, params.precipProb));
  const freezingExcess = params.tempP10F < 32 ? (32 - params.tempP10F) / 32 : 0;

  const sustainedExcess = Math.max(0, windMean - 12);
  const gustTailExcess = Math.max(0, windP90 - 18);
  const precipFactor = precipProb >= 0.35 ? (precipProb - 0.25) / 0.75 : 0;

  const spreadShrink = 1 / (1 + 0.04 * Math.max(0, params.ensembleSpreadMph));

  const rawPassEpaDelta = -Math.min(
    0.18,
    0.0065 * sustainedExcess + 0.0024 * gustTailExcess + 0.032 * precipFactor + 0.022 * freezingExcess,
  );
  const rawTotalPtsDelta = -Math.min(
    6.5,
    0.26 * sustainedExcess + 0.095 * gustTailExcess + 1.35 * precipFactor + 0.85 * freezingExcess,
  );
  const rawFg45Delta = -Math.min(
    0.22,
    0.008 * Math.max(0, windMean - 10) + 0.004 * Math.max(0, windP90 - 15) + 0.03 * precipFactor,
  );
  const rawRushProeShift = -Math.min(
    0.12,
    0.0045 * sustainedExcess + 0.0016 * gustTailExcess + 0.025 * precipFactor,
  );

  // Small, uncertainty-tempered Layer-5 family delta for the single reasoning pass
  const layer5WeatherFamilyDelta = round4(
    Math.max(-0.08, Math.min(0, (rawTotalPtsDelta / 80) * spreadShrink)),
  );

  return {
    weatherZeroedByRoof: false,
    roofGateReason:
      params.roofStatus === "RETRACTABLE_OPEN"
        ? "RETRACTABLE_ROOF_OPEN_SIGNAL_ACTIVE"
        : "OUTDOOR_STADIUM_SIGNAL_ACTIVE",
    passEpaDelta: round4(rawPassEpaDelta * spreadShrink),
    expectedTotalPointsDelta: round3(rawTotalPtsDelta * spreadShrink),
    fgMakeProbDeltaOver45Yd: round4(rawFg45Delta * spreadShrink),
    rushProeShift: round4(rawRushProeShift * spreadShrink),
    layer5WeatherFamilyDelta,
  };
}

export function buildWeatherNextSignalFromMembers(params: {
  readonly homeTeam: string;
  readonly members: readonly WeatherNextEnsembleMemberSample[];
  readonly forecastInitUtc: string;
  readonly source: WeatherNextEnsembleSignal["source"];
  readonly retractableReportStatus?: "OPEN" | "CLOSED" | "PENDING" | null;
}): WeatherNextEnsembleSignal {
  if (params.members.length === 0) {
    throw new Error("WeatherNext member samples cannot be empty");
  }
  const entry = resolveStadiumRoofEntry(params.homeTeam) ?? {
    team: params.homeTeam.trim().toUpperCase(),
    stadium: `${params.homeTeam.trim().toUpperCase()} Stadium`,
    roofCategory: "OUTDOOR" as RoofCategory,
    lat: 0,
    lon: 0,
  };
  const roofStatus = resolveEffectiveRoofStatus(entry.roofCategory, params.retractableReportStatus);

  const winds = params.members.map((m) => Math.max(0, m.windMph));
  const precipsIn = params.members.map((m) => Math.max(0, m.precipIn));
  const temps = params.members.map((m) => m.tempF);
  const humidities = params.members.map((m) => Math.max(0, Math.min(100, m.humidityPct)));

  const windMeanMph = round3(winds.reduce((s, v) => s + v, 0) / winds.length);
  const windQuantilesMph = computeQuantiles(winds);
  const ensembleSpreadMph = round3(Math.max(0, windQuantilesMph.p90 - windQuantilesMph.p10));
  const pWindGte15 = round3(winds.filter((w) => w >= 15).length / winds.length);
  const pWindGte20 = round3(winds.filter((w) => w >= 20).length / winds.length);

  const hasExplicitPrecipProb = params.members.some((m) => typeof m.precipProb === "number");
  const precipProb = hasExplicitPrecipProb
    ? round3(
        params.members.reduce((s, m) => s + Math.max(0, Math.min(1, (m.precipProb ?? 0) > 1 ? (m.precipProb ?? 0) / 100 : (m.precipProb ?? 0))), 0) /
          params.members.length,
      )
    : round3(precipsIn.filter((p) => p >= 0.01).length / precipsIn.length);
  const expectedPrecipIn = round3(precipsIn.reduce((s, v) => s + v, 0) / precipsIn.length);
  const tempRangeF = computeQuantiles(temps);
  const humidityPct = computeQuantiles(humidities);

  const layer5Adjustments = computeRoofGatedLayer5Adjustments({
    roofStatus,
    windMeanMph,
    windP90Mph: windQuantilesMph.p90,
    precipProb,
    tempP10F: tempRangeF.p10,
    ensembleSpreadMph,
  });

  return {
    team: entry.team,
    stadium: entry.stadium,
    roofCategory: entry.roofCategory,
    roofStatus,
    forecastInitUtc: params.forecastInitUtc,
    source: params.source,
    memberCount: params.members.length,
    windMeanMph,
    windQuantilesMph,
    ensembleSpreadMph,
    pWindGte15,
    pWindGte20,
    precipProb,
    expectedPrecipIn,
    tempRangeF,
    humidityPct,
    layer5Adjustments,
  };
}

function readJsonSearchRoots<T>(relativePathParts: readonly string[], searchRoots?: readonly string[]): T | null {
  try {
    const roots =
      searchRoots && searchRoots.length > 0
        ? [...searchRoots]
        : [process.cwd(), resolve(process.cwd(), ".."), resolve(process.cwd(), "../..")];
    for (const root of roots) {
      const candidate = join(root, ...relativePathParts);
      if (existsSync(candidate)) {
        return JSON.parse(readFileSync(candidate, "utf8")) as T;
      }
    }
  } catch {
    return null;
  }
  return null;
}

export function loadVerifiedWeatherNext50mSnapshot(
  searchRoots?: readonly string[],
): VerifiedWeatherNext50mSnapshot | null {
  return readJsonSearchRoots<VerifiedWeatherNext50mSnapshot>(
    ["data", "weather", "weathernext_50m_active_slate.json"],
    searchRoots,
  );
}

export function loadWeek13HistoricWeatherVerification(
  searchRoots?: readonly string[],
): Week13HistoricVerificationArtifact | null {
  return readJsonSearchRoots<Week13HistoricVerificationArtifact>(
    ["data", "weather", "week13_historic_outdoor_verification_2026_12_07.json"],
    searchRoots,
  );
}

/**
 * Rule 4 (Proof before promotion): The homepage WeatherNext feature block stays
 * held behind this check until verified 50-member BigQuery WeatherNext data has
 * landed and the explicit homepage promotion flag is armed.
 */
export function isWeatherNextHomepagePromoLive(
  env: NodeJS.ProcessEnv = process.env,
  searchRoots?: readonly string[],
): boolean {
  if (env["WEATHERNEXT_HOMEPAGE_PROMO_ENABLED"]?.trim().toLowerCase() !== "true") {
    return false;
  }
  const snapshot = loadVerifiedWeatherNext50mSnapshot(searchRoots);
  return Boolean(
    snapshot &&
      snapshot.verified === true &&
      snapshot.memberCount === 50 &&
      Array.isArray(snapshot.games) &&
      snapshot.games.length > 0,
  );
}

type FetchLike = (url: string, init?: RequestInit) => Promise<Response>;

function parseWindSpeedMph(raw: string | undefined): number {
  if (!raw) return 0;
  const nums = raw.match(/\d+/g)?.map((n) => Number(n)) ?? [];
  if (nums.length === 0) return 0;
  return nums.reduce((s, v) => s + v, 0) / nums.length;
}

/**
 * Fetch up to 8 hourly NWS periods around kickoff for outdoor games so the
 * /weather showcase renders empirical outcome spreads (never a single point estimate)
 * even while WeatherNext BigQuery sync runs on its GCP credentialed schedule.
 */
export async function loadMultiHourNwsWindowDistributions(
  teams: ReadonlyArray<{ readonly homeTeam: string; readonly kickoffUtc?: string }>,
  fetcher: FetchLike = fetch,
): Promise<Map<string, WeatherNextEnsembleSignal>> {
  const out = new Map<string, WeatherNextEnsembleSignal>();
  const uniqueHomes = Array.from(new Set(teams.map((t) => t.homeTeam.trim().toUpperCase()))).filter(Boolean);
  const headers = {
    Accept: "application/geo+json",
    "User-Agent": "GalaxySportsEdge/1.0 (https://galaxysportsedge.com)",
  };

  await Promise.allSettled(
    uniqueHomes.map(async (homeTeam) => {
      const entry = resolveStadiumRoofEntry(homeTeam);
      if (!entry) return;
      if (entry.roofCategory !== "OUTDOOR") {
        const zeroSignal = buildWeatherNextSignalFromMembers({
          homeTeam,
          members: [{ windMph: 0, precipIn: 0, precipProb: 0, tempF: 70, humidityPct: 45 }],
          forecastInitUtc: new Date().toISOString(),
          source: "nws_hourly_window",
          retractableReportStatus: entry.roofCategory === "RETRACTABLE" ? "PENDING" : null,
        });
        out.set(homeTeam, zeroSignal);
        return;
      }

      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 8000);
      try {
        const ptRes = await fetcher(
          `https://api.weather.gov/points/${entry.lat.toFixed(4)},${entry.lon.toFixed(4)}`,
          { headers, signal: controller.signal, cache: "no-store" },
        );
        if (!ptRes.ok) return;
        const ptJson = (await ptRes.json()) as { properties?: { forecastHourly?: string } };
        const hourlyUrl = ptJson.properties?.forecastHourly;
        if (!hourlyUrl) return;
        const fcRes = await fetcher(hourlyUrl, {
          headers,
          signal: controller.signal,
          cache: "no-store",
        });
        if (!fcRes.ok) return;
        const fcJson = (await fcRes.json()) as {
          properties?: {
            generatedAt?: string;
            periods?: Array<{
              temperature?: number;
              windSpeed?: string;
              probabilityOfPrecipitation?: { value?: number | null };
              relativeHumidity?: { value?: number | null };
              startTime?: string;
            }>;
          };
        };
        const periods = (fcJson.properties?.periods ?? []).slice(0, 8);
        if (periods.length === 0) return;

        const samples: WeatherNextEnsembleMemberSample[] = periods.map((p) => {
          const pop = Number(p.probabilityOfPrecipitation?.value ?? 0);
          return {
            windMph: parseWindSpeedMph(p.windSpeed),
            precipProb: pop / 100,
            precipIn: pop >= 50 ? 0.04 : 0,
            tempF: Number(p.temperature ?? 50),
            humidityPct: Number(p.relativeHumidity?.value ?? 60),
          };
        });
        const initUtc =
          fcJson.properties?.generatedAt ?? periods[0]?.startTime ?? new Date().toISOString();
        out.set(
          homeTeam,
          buildWeatherNextSignalFromMembers({
            homeTeam,
            members: samples,
            forecastInitUtc: initUtc,
            source: "nws_hourly_window",
          }),
        );
      } catch {
        // Degrade cleanly per stadium without taking down /weather.
      } finally {
        clearTimeout(timer);
      }
    }),
  );

  return out;
}
