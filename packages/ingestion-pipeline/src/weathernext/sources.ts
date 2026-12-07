/**
 * WeatherNext sources.
 *
 * One interface, three implementations:
 *  - BigQueryWeatherNextSource  — PRIMARY. WeatherNext Gen, all 50 members,
 *    published on BigQuery under Garrett's accepted data-access grant
 *    (Dec 7 2026). One query per forecast cycle covers every venue.
 *  - EarthEngineWeatherNextSource — drop-in alternate for the same Gen data
 *    (Earth Engine asset projects/gcp-public-data-weathernext/assets/
 *    126478713_1_0). Earth Engine reductions need a server-side EE context,
 *    so this adapter talks to a small proxy endpoint (WEATHERNEXT_EE_PROXY_URL)
 *    that returns the shared row shape; without one it refuses loudly.
 *  - OpenMeteoWeatherNextSource — WeatherNext 2 ensemble (64 members) as
 *    republished by Open-Meteo, no key required. This is the feed the
 *    verification script runs against and the interim feed until the
 *    BigQuery table is configured; every signal records which source
 *    produced it, so the two are never confused downstream.
 *
 * Credentials come from the environment only. Nothing is hardcoded and no
 * credential value is ever printed or logged here.
 *
 * Licensing: historic WeatherNext experimental data is CC BY 4.0
 * (attribution: Google DeepMind WeatherNext); real-time experimental data is
 * under the GDM Real-Time Weather Forecasting Experimental Data Terms of
 * Use. Experimental data — never an official warning source.
 */

import { createSign } from "node:crypto";
import { readFile } from "node:fs/promises";

import type { EnsembleForecast, EnsembleHour, MemberHour } from "./types.js";
import type { NflVenueInfo } from "./venues.js";

export class SourceNotConfiguredError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SourceNotConfiguredError";
  }
}

export interface FetchWindow {
  readonly startUtc: string;
  readonly endUtc: string;
}

export interface WeatherNextSource {
  readonly id: string;
  /** The newest forecast initialization this source can serve right now. */
  latestInitTime(nowUtc: string): Promise<string>;
  /**
   * ONE batched pull: every venue, one init, one call. Returns forecasts
   * keyed by team code. A venue absent from the map failed individually;
   * the pipeline turns that into a MISSING signal for that game only.
   */
  fetchBatch(
    initTimeUtc: string,
    venues: readonly NflVenueInfo[],
    window: FetchWindow,
  ): Promise<ReadonlyMap<string, EnsembleForecast>>;
}

export const msToMph = (ms: number): number => ms * 2.236936;
export const kelvinToF = (k: number): number => ((k - 273.15) * 9) / 5 + 32;

/** Snap a coordinate to the WeatherNext 0.25° grid. */
export function snapToGrid(v: number): number {
  return Math.round(v * 4) / 4;
}

// ---------------------------------------------------------------------------
// Open-Meteo — WeatherNext 2 ensemble (interim / verification feed)
// ---------------------------------------------------------------------------

const OPEN_METEO_ENSEMBLE_URL = "https://ensemble-api.open-meteo.com/v1/ensemble";
export const OPEN_METEO_MODEL = "google_weathernext2_ensemble";

/** WeatherNext 2 initializes at 00Z and 12Z. */
export function weatherNext2InitBoundary(nowUtc: string): string {
  const now = new Date(nowUtc);
  const boundary = new Date(
    Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), now.getUTCHours() >= 12 ? 12 : 0),
  );
  return boundary.toISOString();
}

interface OpenMeteoLocationResponse {
  readonly hourly?: Record<string, readonly (number | null)[]>;
}

export class OpenMeteoWeatherNextSource implements WeatherNextSource {
  readonly id = "weathernext2-openmeteo";
  private readonly fetchImpl: typeof fetch;
  private readonly pastDays: number;

  constructor(opts: { fetchImpl?: typeof fetch; pastDays?: number } = {}) {
    this.fetchImpl = opts.fetchImpl ?? fetch;
    this.pastDays = opts.pastDays ?? 0;
  }

  async latestInitTime(nowUtc: string): Promise<string> {
    return weatherNext2InitBoundary(nowUtc);
  }

  async fetchBatch(
    initTimeUtc: string,
    venues: readonly NflVenueInfo[],
    window: FetchWindow,
  ): Promise<ReadonlyMap<string, EnsembleForecast>> {
    if (venues.length === 0) return new Map();
    const now = new Date();
    const startDay = new Date(window.startUtc);
    const endDay = new Date(window.endUtc);
    const msPerDay = 86_400_000;
    const pastDays = Math.max(
      this.pastDays,
      Math.max(0, Math.floor((Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()) - Date.UTC(startDay.getUTCFullYear(), startDay.getUTCMonth(), startDay.getUTCDate())) / msPerDay)),
    );
    const forecastDays = Math.min(
      16,
      Math.max(1, Math.ceil((Date.UTC(endDay.getUTCFullYear(), endDay.getUTCMonth(), endDay.getUTCDate()) - Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate())) / msPerDay) + 1),
    );

    const params = new URLSearchParams({
      latitude: venues.map((v) => v.lat).join(","),
      longitude: venues.map((v) => v.lon).join(","),
      hourly: "wind_speed_10m,temperature_2m,precipitation,relative_humidity_2m",
      models: OPEN_METEO_MODEL,
      timezone: "UTC",
      wind_speed_unit: "mph",
      temperature_unit: "fahrenheit",
      past_days: String(pastDays),
      forecast_days: String(forecastDays),
    });
    const res = await this.fetchImpl(`${OPEN_METEO_ENSEMBLE_URL}?${params.toString()}`);
    if (!res.ok) {
      throw new Error(`Open-Meteo ensemble API HTTP ${res.status}`);
    }
    const raw = (await res.json()) as OpenMeteoLocationResponse | OpenMeteoLocationResponse[];
    const locations = Array.isArray(raw) ? raw : [raw];

    const out = new Map<string, EnsembleForecast>();
    venues.forEach((venue, i) => {
      const loc = locations[i];
      if (!loc?.hourly) return;
      const forecast = parseOpenMeteoLocation(loc, venue, initTimeUtc, this.id, window);
      if (forecast) out.set(venue.team, forecast);
    });
    return out;
  }
}

/** Open-Meteo returns naive ISO times ("2026-12-06T18:00") for timezone=UTC. Parse them AS UTC. */
function parseOpenMeteoTime(t: string): Date {
  if (t.endsWith("Z") || /[+-]\d{2}:\d{2}$/.test(t)) return new Date(t);
  return new Date(t.length === 16 ? `${t}:00Z` : `${t}Z`);
}

function parseOpenMeteoLocation(
  loc: OpenMeteoLocationResponse,
  venue: NflVenueInfo,
  initTimeUtc: string,
  sourceId: string,
  window: FetchWindow,
): EnsembleForecast | null {
  const hourly = loc.hourly as Record<string, readonly (number | null)[]>;
  const times = (hourly["time"] ?? []) as unknown as readonly string[];
  if (times.length === 0) return null;

  // Humidity is NOT a usability requirement: Open-Meteo's derived humidity
  // is absent (null) in archived WeatherNext 2 runs. It passes through as
  // null per member-hour instead of vetoing the whole ensemble.
  const vars = ["wind_speed_10m", "temperature_2m", "precipitation"] as const;
  // Member suffixes: "" is the control run, then _member01.._memberNN.
  const suffixes: string[] = [""];
  for (const key of Object.keys(hourly)) {
    const m = /^wind_speed_10m_member(\d+)$/.exec(key);
    if (m) suffixes.push(`_member${m[1]}`);
  }
  suffixes.sort();

  const startMs = new Date(window.startUtc).getTime();
  const endMs = new Date(window.endUtc).getTime();
  const idx: number[] = [];
  times.forEach((t, i) => {
    const ms = parseOpenMeteoTime(t).getTime();
    if (ms >= startMs && ms <= endMs) idx.push(i);
  });
  if (idx.length === 0) return null;

  // A member is usable only if every variable is present at every window
  // hour. Partial members are dropped whole — never patched with substitutes.
  const usable = suffixes.filter((sfx) =>
    vars.every((v) => {
      const series = hourly[`${v}${sfx}`];
      return series !== undefined && idx.every((i) => typeof series[i] === "number");
    }),
  );
  if (usable.length === 0) return null;

  const hours: EnsembleHour[] = idx.map((i) => ({
    validTimeUtc: parseOpenMeteoTime(times[i] as string).toISOString(),
    members: usable.map((sfx): MemberHour => ({
      windMph: (hourly[`wind_speed_10m${sfx}`] as readonly number[])[i] as number,
      tempF: (hourly[`temperature_2m${sfx}`] as readonly number[])[i] as number,
      precipMmPerHour: (hourly[`precipitation${sfx}`] as readonly number[])[i] as number,
      humidityPct:
        (hourly[`relative_humidity_2m${sfx}`] as readonly (number | null)[])[i] ?? null,
    })),
  }));

  return {
    sourceId,
    initTimeUtc,
    initTimeApproximate: true,
    venue,
    memberCount: usable.length,
    hours,
  };
}

// ---------------------------------------------------------------------------
// BigQuery — WeatherNext Gen (primary, under Garrett's access grant)
// ---------------------------------------------------------------------------

export interface BigQueryColumnMap {
  readonly initTime: string;
  readonly forecastTime: string;
  readonly latitude: string;
  readonly longitude: string;
  readonly member: string;
  /** 2m temperature, Kelvin. */
  readonly temperatureK: string;
  /** 10m wind speed, m/s. */
  readonly windSpeedMs: string;
  /** Total precipitation accumulated over the forecast step, metres. */
  readonly precipAccumM: string;
  /** Relative humidity, percent. */
  readonly humidityPct: string;
}

/**
 * Default column names follow the published WeatherNext Gen variable naming.
 * CONFIRM against the live dataset schema at the first credentialed run and
 * override via WEATHERNEXT_BQ_COLUMNS (JSON) if the table differs — see
 * docs/WEATHERNEXT_INGESTION.md. The row contract after this mapping is fixed.
 */
export const DEFAULT_BQ_COLUMNS: BigQueryColumnMap = {
  initTime: "init_time",
  forecastTime: "forecast_time",
  latitude: "latitude",
  longitude: "longitude",
  member: "member",
  temperatureK: "temperature_2m",
  windSpeedMs: "wind_speed_10m",
  precipAccumM: "total_precipitation",
  humidityPct: "relative_humidity_2m",
};

interface BigQueryRow {
  readonly team: string;
  readonly validTimeUtc: string;
  readonly member: number;
  readonly windMph: number;
  readonly precipMmPerStep: number;
  readonly tempF: number;
  readonly humidityPct: number;
}

export class BigQueryWeatherNextSource implements WeatherNextSource {
  readonly id = "weathernext-gen-bigquery";
  private readonly fetchImpl: typeof fetch;
  private readonly env: NodeJS.ProcessEnv;
  private cachedToken: { token: string; expiresAtMs: number } | null = null;

  constructor(opts: { fetchImpl?: typeof fetch; env?: NodeJS.ProcessEnv } = {}) {
    this.fetchImpl = opts.fetchImpl ?? fetch;
    this.env = opts.env ?? process.env;
  }

  private projectId(): string {
    return this.env.WEATHERNEXT_GCP_PROJECT ?? this.env.GCP_PROJECT ?? "galaxysportsedge";
  }

  private table(): string {
    const t = this.env.WEATHERNEXT_BQ_TABLE;
    if (!t) {
      throw new SourceNotConfiguredError(
        "WEATHERNEXT_BQ_TABLE is not set. Point it at the WeatherNext Gen BigQuery table visible under the allowlisted Google account (dataset granted Dec 7 2026), e.g. `project.dataset.table`. See docs/WEATHERNEXT_INGESTION.md.",
      );
    }
    return t;
  }

  private columns(): BigQueryColumnMap {
    const raw = this.env.WEATHERNEXT_BQ_COLUMNS;
    if (!raw) return DEFAULT_BQ_COLUMNS;
    return { ...DEFAULT_BQ_COLUMNS, ...(JSON.parse(raw) as Partial<BigQueryColumnMap>) };
  }

  /** Access token from env, or a service-account key file via OAuth exchange. Never logged. */
  private async accessToken(): Promise<string> {
    const direct = this.env.WEATHERNEXT_BQ_ACCESS_TOKEN;
    if (direct) return direct;
    if (this.cachedToken && this.cachedToken.expiresAtMs > Date.now() + 60_000) {
      return this.cachedToken.token;
    }
    const keyPath = this.env.GOOGLE_APPLICATION_CREDENTIALS;
    if (!keyPath) {
      throw new SourceNotConfiguredError(
        "No BigQuery credential available: set WEATHERNEXT_BQ_ACCESS_TOKEN, or GOOGLE_APPLICATION_CREDENTIALS to a service-account key file for an account on the WeatherNext allowlist. The data grant is tied to Garrett's Google account, so this environment may legitimately have no credential — see docs/WEATHERNEXT_INGESTION.md for what unblocks it.",
      );
    }
    const key = JSON.parse(await readFile(keyPath, "utf8")) as {
      client_email: string;
      private_key: string;
    };
    const nowSec = Math.floor(Date.now() / 1000);
    const header = Buffer.from(JSON.stringify({ alg: "RS256", typ: "JWT" })).toString("base64url");
    const claim = Buffer.from(
      JSON.stringify({
        iss: key.client_email,
        scope: "https://www.googleapis.com/auth/bigquery.readonly",
        aud: "https://oauth2.googleapis.com/token",
        iat: nowSec,
        exp: nowSec + 3600,
      }),
    ).toString("base64url");
    const signer = createSign("RSA-SHA256");
    signer.update(`${header}.${claim}`);
    const signature = signer.sign(key.private_key, "base64url");
    const assertion = `${header}.${claim}.${signature}`;
    const res = await this.fetchImpl("https://oauth2.googleapis.com/token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer",
        assertion,
      }).toString(),
    });
    if (!res.ok) throw new Error(`Google OAuth token exchange HTTP ${res.status}`);
    const body = (await res.json()) as { access_token: string; expires_in: number };
    this.cachedToken = {
      token: body.access_token,
      expiresAtMs: Date.now() + body.expires_in * 1000,
    };
    return body.access_token;
  }

  private async runQuery(sql: string, params: Record<string, string>): Promise<Record<string, unknown>[]> {
    const token = await this.accessToken();
    const project = this.projectId();
    const maxBytes = this.env.WEATHERNEXT_BQ_MAX_BYTES_BILLED ?? "1000000000";
    const res = await this.fetchImpl(
      `https://bigquery.googleapis.com/bigquery/v2/projects/${project}/jobs`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          kind: "bigquery#job",
          configuration: {
            query: {
              query: sql,
              useLegacySql: false,
              useQueryCache: true,
              maximumBytesBilled: maxBytes,
              parameterMode: "NAMED",
              queryParameters: Object.entries(params).map(([name, value]) => ({
                name,
                parameterType: { type: "TIMESTAMP" },
                parameterValue: { value },
              })),
            },
          },
        }),
      },
    );
    if (!res.ok) {
      throw new Error(`BigQuery jobs.insert HTTP ${res.status}: ${(await res.text()).slice(0, 300)}`);
    }
    const job = (await res.json()) as {
      jobReference?: { jobId?: string; location?: string };
      status?: { state?: string };
      jobComplete?: boolean;
    };
    const jobId = job.jobReference?.jobId;
    if (!jobId) throw new Error("BigQuery job created without a jobId");
    // Poll to completion (bounded).
    let result = job as unknown as Record<string, unknown>;
    for (let attempt = 0; attempt < 60; attempt += 1) {
      const r = await this.fetchImpl(
        `https://bigquery.googleapis.com/bigquery/v2/projects/${project}/queries/${jobId}?location=${job.jobReference?.location ?? "US"}`,
        { headers: { Authorization: `Bearer ${token}` } },
      );
      if (!r.ok) throw new Error(`BigQuery getQueryResults HTTP ${r.status}`);
      result = (await r.json()) as Record<string, unknown>;
      if (result["jobComplete"]) break;
      await new Promise((resolve) => setTimeout(resolve, 2000));
    }
    if (!result["jobComplete"]) throw new Error("BigQuery query did not complete in time");
    const errors = result["errors"] as unknown[] | undefined;
    if (errors && errors.length > 0) {
      throw new Error(`BigQuery query errors: ${JSON.stringify(errors).slice(0, 300)}`);
    }
    const fields = ((result["schema"] as { fields?: { name: string }[] } | undefined)?.fields ?? []).map((f) => f.name);
    const rows = (result["rows"] as { f: { v: unknown }[] }[] | undefined) ?? [];
    return rows.map((row) => {
      const obj: Record<string, unknown> = {};
      fields.forEach((name, i) => {
        obj[name] = row.f[i]?.v ?? null;
      });
      return obj;
    });
  }

  async latestInitTime(nowUtc: string): Promise<string> {
    const cols = this.columns();
    const rows = await this.runQuery(
      `SELECT FORMAT_TIMESTAMP('%Y-%m-%dT%H:%M:%SZ', MAX(${cols.initTime})) AS latest_init FROM \`${this.table()}\` WHERE ${cols.initTime} <= @now`,
      { now: nowUtc },
    );
    const latest = rows[0]?.["latest_init"];
    if (typeof latest !== "string") {
      throw new Error("BigQuery returned no WeatherNext init times at or before now");
    }
    return latest;
  }

  async fetchBatch(
    initTimeUtc: string,
    venues: readonly NflVenueInfo[],
    window: FetchWindow,
  ): Promise<ReadonlyMap<string, EnsembleForecast>> {
    if (venues.length === 0) return new Map();
    const cols = this.columns();
    const venueRows = venues
      .map(
        (v) =>
          `SELECT '${v.team}' AS team, ${snapToGrid(v.lat)} AS glat, ${snapToGrid(v.lon)} AS glon`,
      )
      .join("\nUNION ALL\n");
    // ONE query for every venue, one init, the union window. Venue cells are
    // snapped to the 0.25° grid; rows come back per member per native step.
    const sql = `
WITH venues AS (${venueRows})
SELECT
  v.team AS team,
  FORMAT_TIMESTAMP('%Y-%m-%dT%H:%M:%SZ', t.${cols.forecastTime}) AS valid_time,
  CAST(t.${cols.member} AS INT64) AS member,
  t.${cols.windSpeedMs} AS wind_ms,
  t.${cols.temperatureK} AS temp_k,
  t.${cols.precipAccumM} AS precip_m,
  t.${cols.humidityPct} AS humidity
FROM \`${this.table()}\` t
JOIN venues v
  ON t.${cols.latitude} = v.glat AND t.${cols.longitude} = v.glon
WHERE t.${cols.initTime} = @init
  AND t.${cols.forecastTime} BETWEEN @win_start AND @win_end
ORDER BY v.team, t.${cols.forecastTime}, member`;
    const rows = await this.runQuery(sql, {
      init: initTimeUtc,
      win_start: window.startUtc,
      win_end: window.endUtc,
    });

    const byTeam = new Map<string, BigQueryRow[]>();
    for (const r of rows) {
      const team = String(r["team"]);
      const list = byTeam.get(team) ?? [];
      list.push({
        team,
        validTimeUtc: String(r["valid_time"]),
        member: Number(r["member"]),
        windMph: msToMph(Number(r["wind_ms"])),
        tempF: kelvinToF(Number(r["temp_k"])),
        humidityPct: Number(r["humidity"]),
        // Step accumulation is converted to an hourly rate in resampleHourly,
        // which knows the native step; stash raw metres here as mm/step.
        precipMmPerStep: Number(r["precip_m"]) * 1000,
      });
      byTeam.set(team, list);
    }

    const out = new Map<string, EnsembleForecast>();
    for (const venue of venues) {
      const teamRows = byTeam.get(venue.team);
      if (!teamRows || teamRows.length === 0) continue;
      out.set(venue.team, {
        sourceId: this.id,
        initTimeUtc,
        initTimeApproximate: false,
        venue,
        memberCount: new Set(teamRows.map((r) => r.member)).size,
        hours: resampleHourly(teamRows),
      });
    }
    return out;
  }
}

/**
 * Resample native-step rows (WeatherNext Gen is 6-hourly) to hourly member
 * series. Wind / temperature / humidity are linearly interpolated;
 * precipitation is a step accumulation, so it is spread evenly as a rate
 * across the step's hours (documented approximation — totals are preserved).
 */
export function resampleHourly(rows: readonly BigQueryRow[]): EnsembleHour[] {
  const times = [...new Set(rows.map((r) => r.validTimeUtc))].sort();
  if (times.length === 0) return [];
  const members = [...new Set(rows.map((r) => r.member))].sort((a, b) => a - b);
  const lookup = new Map<string, BigQueryRow>();
  for (const r of rows) lookup.set(`${r.validTimeUtc}|${r.member}`, r);

  const stepHours =
    times.length > 1
      ? (new Date(times[1] as string).getTime() - new Date(times[0] as string).getTime()) / 3_600_000
      : 1;

  const startMs = new Date(times[0] as string).getTime();
  const endMs = new Date(times[times.length - 1] as string).getTime();
  const out: EnsembleHour[] = [];
  for (let ms = startMs; ms <= endMs; ms += 3_600_000) {
    const iso = new Date(ms).toISOString();
    const memberHours: MemberHour[] = members.map((member) => {
      // Bracketing native steps: lo = latest step at or before ms,
      // hi = earliest step at or after ms.
      let lo = times[0] as string;
      let hi = times[times.length - 1] as string;
      for (const t of times) {
        if (new Date(t).getTime() <= ms) lo = t;
      }
      for (const t of times) {
        if (new Date(t).getTime() >= ms) {
          hi = t;
          break;
        }
      }
      const loRow = lookup.get(`${lo}|${member}`);
      const hiRow = lookup.get(`${hi}|${member}`);
      if (!loRow) throw new Error(`missing native row at ${lo} for member ${member}`);
      const span = new Date(hi).getTime() - new Date(lo).getTime();
      const frac = span === 0 ? 0 : (ms - new Date(lo).getTime()) / span;
      const lerp = (a: number, b: number): number => a + frac * (b - a);
      return {
        windMph: hiRow ? lerp(loRow.windMph, hiRow.windMph) : loRow.windMph,
        tempF: hiRow ? lerp(loRow.tempF, hiRow.tempF) : loRow.tempF,
        humidityPct: hiRow ? lerp(loRow.humidityPct, hiRow.humidityPct) : loRow.humidityPct,
        precipMmPerHour: loRow.precipMmPerStep / stepHours,
      };
    });
    out.push({ validTimeUtc: iso, members: memberHours });
  }
  return out;
}

// ---------------------------------------------------------------------------
// Earth Engine — WeatherNext Gen (drop-in alternate)
// ---------------------------------------------------------------------------

export const EARTH_ENGINE_ASSET = "projects/gcp-public-data-weathernext/assets/126478713_1_0";

export class EarthEngineWeatherNextSource implements WeatherNextSource {
  readonly id = "weathernext-gen-earthengine";
  private readonly fetchImpl: typeof fetch;
  private readonly env: NodeJS.ProcessEnv;

  constructor(opts: { fetchImpl?: typeof fetch; env?: NodeJS.ProcessEnv } = {}) {
    this.fetchImpl = opts.fetchImpl ?? fetch;
    this.env = opts.env ?? process.env;
  }

  private proxyUrl(): string {
    const url = this.env.WEATHERNEXT_EE_PROXY_URL;
    if (!url) {
      throw new SourceNotConfiguredError(
        `Earth Engine reductions for ${EARTH_ENGINE_ASSET} need a server-side Earth Engine context. Set WEATHERNEXT_EE_PROXY_URL to a proxy that runs the EE reduction and returns the shared row shape (see docs/WEATHERNEXT_INGESTION.md), or use the BigQuery source, which needs no proxy.`,
      );
    }
    return url;
  }

  async latestInitTime(nowUtc: string): Promise<string> {
    const res = await this.fetchImpl(`${this.proxyUrl()}/latest-init`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ asset: EARTH_ENGINE_ASSET, nowUtc }),
    });
    if (!res.ok) throw new Error(`EE proxy latest-init HTTP ${res.status}`);
    const body = (await res.json()) as { initTimeUtc: string };
    return body.initTimeUtc;
  }

  async fetchBatch(
    initTimeUtc: string,
    venues: readonly NflVenueInfo[],
    window: FetchWindow,
  ): Promise<ReadonlyMap<string, EnsembleForecast>> {
    const res = await this.fetchImpl(`${this.proxyUrl()}/reduce`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        asset: EARTH_ENGINE_ASSET,
        initTimeUtc,
        window,
        venues: venues.map((v) => ({ team: v.team, lat: v.lat, lon: v.lon })),
      }),
    });
    if (!res.ok) throw new Error(`EE proxy reduce HTTP ${res.status}`);
    // Proxy row contract = BigQueryRow: metric already converted to
    // windMph / tempF / humidityPct, precipMmPerStep = mm accumulated over
    // the native step starting at validTimeUtc.
    const body = (await res.json()) as {
      rows: (BigQueryRow & { team: string })[];
    };
    const byTeam = new Map<string, BigQueryRow[]>();
    for (const r of body.rows) {
      const list = byTeam.get(r.team) ?? [];
      list.push(r);
      byTeam.set(r.team, list);
    }
    const out = new Map<string, EnsembleForecast>();
    for (const venue of venues) {
      const teamRows = byTeam.get(venue.team);
      if (!teamRows || teamRows.length === 0) continue;
      out.set(venue.team, {
        sourceId: this.id,
        initTimeUtc,
        initTimeApproximate: false,
        venue,
        memberCount: new Set(teamRows.map((r) => r.member)).size,
        hours: resampleHourly(teamRows),
      });
    }
    return out;
  }
}

/**
 * Default source selection. Production intent is BigQuery (WeatherNext Gen);
 * until WEATHERNEXT_BQ_TABLE is configured the pipeline runs on the
 * Open-Meteo WeatherNext 2 feed, and every signal's `sourceId` says which.
 */
export function createDefaultSource(env: NodeJS.ProcessEnv = process.env): WeatherNextSource {
  if (env.WEATHERNEXT_BQ_TABLE) return new BigQueryWeatherNextSource({ env });
  if (env.WEATHERNEXT_EE_PROXY_URL) return new EarthEngineWeatherNextSource({ env });
  return new OpenMeteoWeatherNextSource();
}
