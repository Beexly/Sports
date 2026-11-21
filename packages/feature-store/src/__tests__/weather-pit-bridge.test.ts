import { describe, expect, it } from "vitest";
import { InMemoryFeatureStore } from "../store.js";
import { asEntityId, asFeatureId } from "../types.js";
import { admitAsOfWeatherFeatureWrites } from "../weather-pit-bridge.js";

const FIXED_CLOCK = { nowMs: () => Date.parse("2026-11-22T20:00:00.000Z") };
const KICKOFF = "2026-11-22T18:00:00.000Z";
const DECISION = "2026-11-22T16:30:00.000Z";
const ISSUED_BEFORE = "2026-11-22T15:00:00.000Z";
const ISSUED_AFTER = "2026-11-22T17:15:00.000Z";

describe("admitAsOfWeatherFeatureWrites", () => {
  it("admits indoor neutral features into InMemoryFeatureStore", () => {
    const res = admitAsOfWeatherFeatureWrites(
      {
        gameId: "2026_11_DET_CHI",
        kickoffUtc: KICKOFF,
        decisionAsOfUtc: DECISION,
        forecastIssuedUtc: null,
        available: true,
        indoor: true,
        upstream: "indoor-neutral",
        windMph: null,
        windGustMph: null,
        tempF: null,
        precipInch: null,
        precipProbPct: null,
      },
      { clock: FIXED_CLOCK },
    );
    expect(res.ok).toBe(true);
    expect(res.writes).toHaveLength(6);

    const store = new InMemoryFeatureStore({ clock: FIXED_CLOCK });
    for (const w of res.writes) store.put(w);
    const windRec = store.getAsOf({
      featureId: asFeatureId("wx.wind_mph"),
      entityId: asEntityId("2026_11_DET_CHI"),
      asOf: DECISION,
    });
    expect(windRec?.value).toBe(0);
    expect(windRec?.sourceRights).toBe("internal_synthetic");
    expect(windRec?.publicApiEligible).toBe(false);
  });

  it("admits outdoor forecast stamped strictly <= decisionAsOfUtc and refuses future lookahead", () => {
    const okRes = admitAsOfWeatherFeatureWrites(
      {
        gameId: "2026_11_BUF_KC",
        kickoffUtc: KICKOFF,
        decisionAsOfUtc: DECISION,
        forecastIssuedUtc: ISSUED_BEFORE,
        available: true,
        indoor: false,
        upstream: "open-meteo-cc-by",
        windMph: 21,
        windGustMph: 34,
        tempF: 33,
        precipInch: 0.08,
        precipProbPct: 65,
      },
      { clock: FIXED_CLOCK },
    );
    expect(okRes.ok).toBe(true);
    expect(okRes.writes).toHaveLength(6);
    expect(okRes.writes[0]!.sourceRights).toBe("rights_hold");
    expect(okRes.writes[0]!.publicApiEligible).toBe(false);
    expect(okRes.writes[0]!.asOf).toBe(ISSUED_BEFORE);

    const leakyForecast = admitAsOfWeatherFeatureWrites(
      {
        gameId: "2026_11_BUF_KC",
        kickoffUtc: KICKOFF,
        decisionAsOfUtc: DECISION,
        forecastIssuedUtc: ISSUED_AFTER,
        available: true,
        indoor: false,
        upstream: "nws-public-domain",
        windMph: 21,
        windGustMph: 34,
        tempF: 33,
        precipInch: 0.08,
        precipProbPct: 65,
      },
      { clock: FIXED_CLOCK },
    );
    expect(leakyForecast.ok).toBe(false);
    expect(leakyForecast.code).toBe("future_leak");
    expect(leakyForecast.rejectedReason).toBe("forecast_issued_after_decision_asof");
    expect(leakyForecast.writes).toHaveLength(0);
  });

  it("rejects decisionAsOfUtc after kickoffUtc and skips unavailable outdoor weather honestly", () => {
    const lateDecision = admitAsOfWeatherFeatureWrites(
      {
        gameId: "2026_11_GB_CHI",
        kickoffUtc: KICKOFF,
        decisionAsOfUtc: "2026-11-22T18:05:00.000Z",
        forecastIssuedUtc: ISSUED_BEFORE,
        available: true,
        indoor: false,
        upstream: "nws-public-domain",
        windMph: 15,
        windGustMph: 24,
        tempF: 28,
        precipInch: 0,
        precipProbPct: 15,
      },
      { clock: FIXED_CLOCK },
    );
    expect(lateDecision.ok).toBe(false);
    expect(lateDecision.code).toBe("future_leak");
    expect(lateDecision.rejectedReason).toBe("decision_after_kickoff");

    const unavailable = admitAsOfWeatherFeatureWrites(
      {
        gameId: "2026_11_GB_CHI",
        kickoffUtc: KICKOFF,
        decisionAsOfUtc: DECISION,
        forecastIssuedUtc: null,
        available: false,
        indoor: false,
        upstream: "nws-public-domain",
        windMph: null,
        windGustMph: null,
        tempF: null,
        precipInch: null,
        precipProbPct: null,
      },
      { clock: FIXED_CLOCK },
    );
    expect(unavailable.ok).toBe(true);
    expect(unavailable.skippedReason).toBe("weather_unavailable");
    expect(unavailable.writes).toHaveLength(0);
  });
});
