import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { findOutdoorVenue, getStadiumWeatherEnsemble } from "../lib/weather/weathernext-adapter";

function jsonResp(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("weathernext-adapter", () => {
  it("enforces TB Raymond James Stadium is outdoor and contains zero openweathermap URLs", () => {
    const venue = findOutdoorVenue("TB");
    expect(venue.stadium).toBe("Raymond James Stadium");
    const gameWeatherSrc = fs.readFileSync(
      path.resolve(process.cwd(), "lib/weather/game-weather.ts"),
      "utf-8",
    );
    expect(gameWeatherSrc).toContain('team: "TB", stadium: "Raymond James Stadium"');
    const src = fs.readFileSync(
      path.resolve(process.cwd(), "lib/weather/weathernext-adapter.ts"),
      "utf-8",
    );
    expect(src.toLowerCase()).not.toContain("openweathermap");
  });

  it("uses WeatherNext 3 primary and falls back cleanly to Earth2Studio and NWS", async () => {
    const prevKey = process.env.GOOGLE_WEATHER_API_KEY;
    const prevE2 = process.env.EARTH2STUDIO_ENDPOINT_URL;
    try {
      process.env.GOOGLE_WEATHER_API_KEY = "test-key";
      const wn3 = await getStadiumWeatherEnsemble("TB", async (url) => {
        expect(url).toContain("weather.googleapis.com");
        return jsonResp({
          forecastHours: [
            { wind: { speed: { value: 9 }, gust: { value: 15 } }, precipitation: { probability: { percent: 15 } }, temperature: { degrees: 75 } },
            { wind: { speed: { value: 17 }, gust: { value: 25 } }, precipitation: { probability: { percent: 45 } }, temperature: { degrees: 72 } },
          ],
        });
      });
      expect(wn3.provider).toBe("weathernext3");
      expect(wn3.isDome).toBe(false);
      expect(wn3.windMph.p90).toBeGreaterThanOrEqual(wn3.windMph.p10);

      delete process.env.GOOGLE_WEATHER_API_KEY;
      process.env.EARTH2STUDIO_ENDPOINT_URL = "http://127.0.0.1:9001";
      const e2 = await getStadiumWeatherEnsemble("TB", async (url) => {
        expect(url).toContain("127.0.0.1:9001");
        return jsonResp({
          members: [
            { windMph: 11, gustMph: 17, precipPct: 10, tempF: 71 },
            { windMph: 19, gustMph: 28, precipPct: 35, tempF: 68 },
          ],
        });
      });
      expect(e2.provider).toBe("earth2studio");

      delete process.env.EARTH2STUDIO_ENDPOINT_URL;
      const nws = await getStadiumWeatherEnsemble("TB", async (url) => {
        if (url.includes("/points/")) {
          return jsonResp({ properties: { forecastHourly: "https://api.weather.gov/gridpoints/TBW/1,1/forecast/hourly" } });
        }
        return jsonResp({
          properties: {
            periods: [
              { windSpeed: "12 mph", temperature: 76, probabilityOfPrecipitation: { value: 20 } },
              { windSpeed: "14 mph", temperature: 74, probabilityOfPrecipitation: { value: 30 } },
            ],
          },
        });
      });
      expect(nws.provider).toBe("nws");
      expect(nws.windMph.p50).toBe(13);
      expect(nws.windMph.p10).toBe(12.2);
      expect(nws.windMph.p90).toBe(13.8);

      // HTTP 500 (WeatherNext 3) -> HTTP 503 (Earth2Studio) -> HTTP 200 (NWS) with empty windSpeed
      process.env.GOOGLE_WEATHER_API_KEY = "test-key";
      process.env.EARTH2STUDIO_ENDPOINT_URL = "http://127.0.0.1:9001";
      const calls: string[] = [];
      const fallback = await getStadiumWeatherEnsemble("TB", async (url) => {
        calls.push(url);
        const hostname = new URL(url).hostname;
        if (hostname === "weather.googleapis.com") {
          return jsonResp({ error: "upstream unavailable" }, 500);
        }
        if (url.includes("127.0.0.1:9001")) {
          return jsonResp({ error: "model warming" }, 503);
        }
        if (url.includes("/points/")) {
          return jsonResp({ properties: { forecastHourly: "https://api.weather.gov/gridpoints/TBW/1,1/forecast/hourly" } });
        }
        return jsonResp({
          properties: {
            periods: [
              { windSpeed: "", temperature: 70, probabilityOfPrecipitation: { value: null } },
              { windSpeed: "10 mph", temperature: 75, probabilityOfPrecipitation: { value: 25 } },
            ],
          },
        });
      });
      expect(fallback.provider).toBe("nws");
      expect(calls.some((u) => new URL(u).hostname === "weather.googleapis.com")).toBe(true);
      expect(calls.some((u) => u.includes("127.0.0.1:9001"))).toBe(true);
      expect(fallback.windMph.p10).toBe(1);
      expect(fallback.windMph.p50).toBe(5);
      expect(fallback.windMph.p90).toBe(9);
    } finally {
      if (prevKey !== undefined) process.env.GOOGLE_WEATHER_API_KEY = prevKey;
      else delete process.env.GOOGLE_WEATHER_API_KEY;
      if (prevE2 !== undefined) process.env.EARTH2STUDIO_ENDPOINT_URL = prevE2;
      else delete process.env.EARTH2STUDIO_ENDPOINT_URL;
    }
  });
});
