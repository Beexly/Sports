import { afterEach, describe, expect, it, vi } from "vitest";
import {
  fetchWeather,
  NWS_FALLBACK_ATTRIBUTION,
  NWS_USER_AGENT,
  OPEN_METEO_ATTRIBUTION,
  parseNwsHourlyToWeatherResult,
  weatherAtKickoff,
  type NwsHourlyResponse,
} from "@/lib/data-sources/free-adapters/open-meteo";

afterEach(() => {
  vi.restoreAllMocks();
});

const SAMPLE_NWS_HOURLY: NwsHourlyResponse = {
  properties: {
    periods: [
      {
        startTime: "2026-11-29T12:00:00-06:00",
        temperature: 50,
        temperatureUnit: "F",
        windSpeed: "12 mph",
        windGust: "20 mph",
        probabilityOfPrecipitation: { value: 15 },
        relativeHumidity: { value: 64 },
      },
      {
        startTime: "2026-11-29T13:00:00-06:00",
        temperature: 8.5,
        temperatureUnit: "C",
        windSpeed: "5 to 15 mph",
        windGust: null,
        probabilityOfPrecipitation: { value: null },
        relativeHumidity: { value: 70 },
      },
      {
        startTime: "2026-11-29T14:00:00-06:00",
        temperature: 32,
        temperatureUnit: "F",
        windSpeed: "18 km/h",
        probabilityOfPrecipitation: { value: 0 },
        relativeHumidity: { value: null },
      },
    ],
  },
};

describe("parseNwsHourlyToWeatherResult", () => {
  it("maps NWS forecastHourly periods (F/C temp, mph/kmh wind, precip prob, humidity) into WeatherResult", () => {
    const result = parseNwsHourlyToWeatherResult(SAMPLE_NWS_HOURLY, {
      latitude: 39.0489,
      longitude: -94.4839,
      timezone: "America/Chicago",
    });

    expect(result.sourceId).toBe("open-meteo");
    expect(result.latitude).toBe(39.0489);
    expect(result.longitude).toBe(-94.4839);
    expect(result.timezone).toBe("America/Chicago");
    expect(result.attribution).toBe(NWS_FALLBACK_ATTRIBUTION);
    expect(result.hourly).toHaveLength(3);

    expect(result.hourly[0]).toEqual({
      time: "2026-11-29T12:00:00-06:00",
      temperatureC: 10,
      windSpeedKmh: 19.3,
      windGustsKmh: 32.2,
      precipitationMm: null,
      precipitationProbability: 15,
      relativeHumidity: 64,
    });

    expect(result.hourly[1]).toEqual({
      time: "2026-11-29T13:00:00-06:00",
      temperatureC: 8.5,
      windSpeedKmh: 24.1,
      windGustsKmh: null,
      precipitationMm: null,
      precipitationProbability: null,
      relativeHumidity: 70,
    });

    expect(result.hourly[2]).toEqual({
      time: "2026-11-29T14:00:00-06:00",
      temperatureC: 0,
      windSpeedKmh: 18,
      windGustsKmh: null,
      precipitationMm: null,
      precipitationProbability: 0,
      relativeHumidity: null,
    });

    const kickoff = weatherAtKickoff(result, "2026-11-29T18:05:00Z");
    expect(kickoff?.time).toBe("2026-11-29T12:00:00-06:00");
  });

  it("caps returned periods when forecastDays is specified", () => {
    const thirtyPeriods: NwsHourlyResponse = {
      properties: {
        periods: Array.from({ length: 30 }, (_, idx) => ({
          startTime: `2026-11-29T${String(idx % 24).padStart(2, "0")}:00:00Z`,
          temperature: 41,
          temperatureUnit: "F",
          windSpeed: "10 mph",
        })),
      },
    };
    const oneDay = parseNwsHourlyToWeatherResult(thirtyPeriods, { forecastDays: 1 });
    expect(oneDay.hourly).toHaveLength(24);
  });
});

describe("fetchWeather HTTP 429/5xx resilience and fetchImpl preservation", () => {
  it("preserves exact existing single-shot behavior when opts.fetchImpl is explicitly passed", async () => {
    const fetchImpl = vi.fn(async () => new Response("rate limited", { status: 429 })) as unknown as typeof fetch;

    await expect(fetchWeather(39.0489, -94.4839, { fetchImpl })).rejects.toThrow("Open-Meteo HTTP 429");
    expect(fetchImpl).toHaveBeenCalledTimes(1);
  });

  it("retries Open-Meteo once after 400ms on live 429 and falls back to NOAA/NWS api.weather.gov", async () => {
    const calls: Array<{ url: string; headers?: HeadersInit }> = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      calls.push({ url, headers: init?.headers });
      if (url.startsWith("https://api.open-meteo.com/")) {
        return new Response("Too Many Requests", { status: 429 });
      }
      if (url === "https://api.weather.gov/points/39.0489,-94.4839") {
        return new Response(
          JSON.stringify({
            properties: {
              timeZone: "America/Chicago",
              forecastHourly: "https://api.weather.gov/gridpoints/EAX/47,48/forecast/hourly",
            },
          }),
          { status: 200, headers: { "Content-Type": "application/geo+json" } },
        );
      }
      if (url === "https://api.weather.gov/gridpoints/EAX/47,48/forecast/hourly") {
        return new Response(JSON.stringify(SAMPLE_NWS_HOURLY), {
          status: 200,
          headers: { "Content-Type": "application/geo+json" },
        });
      }
      return new Response("Not Found", { status: 404 });
    });

    const result = await fetchWeather(39.0489, -94.4839, { forecastDays: 1 });

    expect(calls.map((c) => c.url)).toEqual([
      expect.stringContaining("https://api.open-meteo.com/v1/forecast?"),
      expect.stringContaining("https://api.open-meteo.com/v1/forecast?"),
      "https://api.weather.gov/points/39.0489,-94.4839",
      "https://api.weather.gov/gridpoints/EAX/47,48/forecast/hourly",
    ]);
    expect(calls[2]?.headers).toEqual({
      "User-Agent": NWS_USER_AGENT,
      Accept: "application/geo+json",
    });
    expect(calls[3]?.headers).toEqual({
      "User-Agent": NWS_USER_AGENT,
      Accept: "application/geo+json",
    });
    expect(result.sourceId).toBe("open-meteo");
    expect(result.attribution).toBe(NWS_FALLBACK_ATTRIBUTION);
    expect(result.hourly[0]?.temperatureC).toBe(10);
    expect(result.hourly[0]?.windSpeedKmh).toBe(19.3);
  });

  it("returns Open-Meteo directly when the 400ms retry recovers from a transient 503", async () => {
    let attempt = 0;
    vi.spyOn(globalThis, "fetch").mockImplementation(async () => {
      attempt += 1;
      if (attempt === 1) {
        return new Response("Service Unavailable", { status: 503 });
      }
      return new Response(
        JSON.stringify({
          latitude: 39.05,
          longitude: -94.48,
          timezone: "America/Chicago",
          hourly: {
            time: ["2026-11-29T12:00"],
            temperature_2m: [11.2],
            wind_speed_10m: [16.5],
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    });

    const result = await fetchWeather(39.0489, -94.4839, { forecastDays: 1 });
    expect(attempt).toBe(2);
    expect(result.attribution).toBe(OPEN_METEO_ATTRIBUTION);
    expect(result.hourly[0]?.temperatureC).toBe(11.2);
  });
});
