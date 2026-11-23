import { describe, expect, it } from "vitest";
import { getAsOfGameWeather } from "./weather-edge.js";

const LAMBEAU = { name: "Lambeau Field", latitude: 44.5013, longitude: -88.0622, isIndoor: false };
const DOME = { name: "Ford Field", latitude: 42.34, longitude: -83.045, isIndoor: true };

describe("gse-weather-edge leak-safe as-of weather contract", () => {
  it("short-circuits indoor dome sites with zero network calls and neutral candidate signals", async () => {
    let networkCalled = false;
    const res = await getAsOfGameWeather(
      { site: DOME, kickoffUtc: "2026-11-26T17:30:00Z", asOfUtc: "2026-11-26T12:00:00Z" },
      {
        fetchJson: async () => {
          networkCalled = true;
          return {};
        },
      },
    );
    expect(networkCalled).toBe(false);
    expect(res.indoor).toBe(true);
    expect(res.source).toBe("indoor-neutral");
    expect(res.candidateSignals.passingSuppressionIndex).toBe(0);
    expect(res.candidateSignals.kickingDifficultyIndex).toBe(0);
  });

  it("rejects lookahead queries when asOfUtc > kickoffUtc", async () => {
    await expect(
      getAsOfGameWeather(
        { site: LAMBEAU, kickoffUtc: "2026-11-26T17:30:00Z", asOfUtc: "2026-11-26T19:00:00Z" },
        { fetchJson: async () => ({}) },
      ),
    ).rejects.toThrow();
  });

  it("computes monotone high-wind passing suppression and kicking difficulty indices from Open-Meteo response", async () => {
    const res = await getAsOfGameWeather(
      { site: LAMBEAU, kickoffUtc: "2026-12-06T18:00:00Z", asOfUtc: "2026-12-06T12:00:00Z" },
      {
        now: () => new Date("2026-12-06T12:00:00Z"),
        fetchJson: async () => ({
          hourly: {
            time: ["2026-12-06T18:00"],
            temperature_2m: [22],
            precipitation: [0.18],
            precipitation_probability: [85],
            wind_speed_10m: [24],
            wind_gusts_10m: [39],
            wind_direction_10m: [290],
          },
        }),
      },
    );
    expect(res.available).toBe(true);
    expect(res.source).toBe("forecast");
    expect(res.candidateSignals.passingSuppressionIndex).toBeGreaterThan(0.5);
    expect(res.candidateSignals.kickingDifficultyIndex).toBeGreaterThan(0.5);
  });
});
