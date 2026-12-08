import { describe, it, expect, vi, afterEach } from "vitest";
import { render } from "@testing-library/react";
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

vi.mock("@/components/ui/nav", () => ({
  Nav: () => <nav data-testid="mock-nav" />,
}));

vi.mock("@/components/ui/footer", () => ({
  Footer: () => <footer data-testid="mock-footer" />,
}));

vi.mock("@/lib/weather/game-weather", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/weather/game-weather")>();
  return {
    ...actual,
    loadNflGameWeather: vi.fn(async () => ({
      generatedAt: "2026-12-07T23:30:00.000Z",
      status: "live" as const,
      venuesLive: 2,
      canPublishPicks: false as const,
      note: "Public domain NWS hourly surface conditions.",
      sourceUrl: "https://api.weather.gov",
      error: null,
      venues: [
        {
          team: "SEA",
          stadium: "Lumen Field",
          status: "ok" as const,
          tempF: 50,
          windMph: 14,
          windDirection: "S",
          precipPct: 49,
          shortForecast: "Rain Likely",
          observedFor: "2026-12-08T01:00:00Z",
          error: null,
        },
        {
          team: "CLE",
          stadium: "Huntington Bank Field",
          status: "ok" as const,
          tempF: 44,
          windMph: 19,
          windDirection: "SW",
          precipPct: 20,
          shortForecast: "Breezy",
          observedFor: "2026-12-08T01:00:00Z",
          error: null,
        },
      ],
    })),
    loadActiveOutdoorMatchups: vi.fn(async () => ({
      season: 2026,
      week: 13,
      matchups: [
        {
          matchup: "DAL @ SEA",
          awayTeam: "DAL",
          homeTeam: "SEA",
          kickoffUtc: "2026-12-08T01:15:00Z",
          venue: "Lumen Field",
          venueTeamKey: "SEA",
        },
      ],
    })),
  };
});

vi.mock("@/lib/weather/weathernext-signal", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/weather/weathernext-signal")>();
  return {
    ...actual,
    loadMultiHourNwsWindowDistributions: vi.fn(async () => {
      const seaSignal = actual.buildWeatherNextSignalFromMembers({
        homeTeam: "SEA",
        forecastInitUtc: "2026-12-07T23:00:00Z",
        source: "nws_hourly_window",
        members: Array.from({ length: 8 }, (_, idx) => ({
          windMph: 11 + idx,
          precipIn: 0.04,
          precipProb: 0.45 + idx * 0.03,
          tempF: 48 + (idx % 4),
          humidityPct: 82,
        })),
      });
      return new Map([["SEA", seaSignal]]);
    }),
  };
});

import {
  ALL_32_STADIUM_ROOF_REGISTRY,
  buildWeatherNextSignalFromMembers,
  isWeatherNextHomepagePromoLive,
} from "@/lib/weather/weathernext-signal";
import {
  evaluateWeatherNextLayer5Signal,
  runMasterSituationalReasoningOverlay,
} from "@sports/prediction-engine";
import { WeatherNextHomepageBlock } from "@/components/weather/weathernext-homepage-block";
import WeatherPage from "@/app/weather/page";

const tempDirs: string[] = [];

function makeTempWorkspace(): string {
  const dir = mkdtempSync(join(tmpdir(), "gse-wn-test-"));
  tempDirs.push(dir);
  mkdirSync(join(dir, "data", "weather"), { recursive: true });
  return dir;
}

afterEach(() => {
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop();
    if (dir) rmSync(dir, { recursive: true, force: true });
  }
});

describe("WeatherNext Layer-5 wiring, roof governance, and /weather showcase", () => {
  it("registers all 32 NFL clubs (21 outdoor team entries across 20 stadiums, 5 retractable, 6 fixed dome entries)", () => {
    expect(ALL_32_STADIUM_ROOF_REGISTRY).toHaveLength(32);
    const uniqueTeams = new Set(ALL_32_STADIUM_ROOF_REGISTRY.map((s) => s.team));
    expect(uniqueTeams.size).toBe(32);

    const outdoor = ALL_32_STADIUM_ROOF_REGISTRY.filter((s) => s.roofCategory === "OUTDOOR");
    const retractable = ALL_32_STADIUM_ROOF_REGISTRY.filter((s) => s.roofCategory === "RETRACTABLE");
    const domes = ALL_32_STADIUM_ROOF_REGISTRY.filter((s) => s.roofCategory === "DOME_CLOSED");

    expect(outdoor).toHaveLength(21);
    expect(new Set(outdoor.map((s) => s.stadium)).size).toBe(20);
    expect(retractable).toHaveLength(5);
    expect(domes).toHaveLength(6);
  });

  it("zeroes closed domes and pending/closed retractables in both Web Layer-5 signal and Engine Layer-5 aggregator", () => {
    const windyMembers = Array.from({ length: 50 }, () => ({
      windMph: 24,
      precipIn: 0.12,
      precipProb: 0.8,
      tempF: 26,
      humidityPct: 88,
    }));

    const detSignal = buildWeatherNextSignalFromMembers({
      homeTeam: "DET",
      members: windyMembers,
      forecastInitUtc: "2026-12-07T18:00:00Z",
      source: "weathernext_gen_50m",
    });
    expect(detSignal.roofStatus).toBe("DOME_CLOSED");
    expect(detSignal.layer5Adjustments.weatherZeroedByRoof).toBe(true);
    expect(detSignal.layer5Adjustments.passEpaDelta).toBe(0);
    expect(detSignal.layer5Adjustments.expectedTotalPointsDelta).toBe(0);

    const dalPendingSignal = buildWeatherNextSignalFromMembers({
      homeTeam: "DAL",
      members: windyMembers,
      forecastInitUtc: "2026-12-07T18:00:00Z",
      source: "weathernext_gen_50m",
      retractableReportStatus: "PENDING",
    });
    expect(dalPendingSignal.roofStatus).toBe("RETRACTABLE_PENDING");
    expect(dalPendingSignal.layer5Adjustments.weatherZeroedByRoof).toBe(true);

    const engineDome = evaluateWeatherNextLayer5Signal({
      homeTeam: "DET",
      roofType: "DOME_CLOSED",
      forecastInitUtc: "2026-12-07T18:00:00Z",
      windMeanMph: 25,
      pWindGte15: 1,
      pWindGte20: 0.9,
      precipProb: 0.9,
      expectedPrecipIn: 0.15,
      tempRangeF: { p10: 25, p50: 28, p90: 31 },
      humidityPct: { p10: 70, p50: 80, p90: 90 },
      ensembleSpreadMph: 2.0,
    });
    expect(engineDome.weatherZeroedByRoof).toBe(true);
    expect(engineDome.totalsDeltaPts).toBe(0);
    expect(engineDome.passingEpaDelta).toBe(0);
    expect(engineDome.kickingFg45Delta).toBe(0);
    expect(engineDome.familyWeatherDelta).toBe(0);
    expect(engineDome.generatesStandalonePick).toBe(false);

    const engineIndClosed = evaluateWeatherNextLayer5Signal({
      homeTeam: "IND",
      roofType: "RETRACTABLE",
      roofReportStatus: "CLOSED",
      forecastInitUtc: "2026-12-07T18:00:00Z",
      windMeanMph: 25,
      pWindGte15: 1,
      pWindGte20: 0.9,
      precipProb: 0.8,
      expectedPrecipIn: 0.1,
      tempRangeF: { p10: 25, p50: 28, p90: 31 },
      humidityPct: { p10: 70, p50: 80, p90: 90 },
      ensembleSpreadMph: 2.0,
    });
    expect(engineIndClosed.weatherZeroedByRoof).toBe(true);
    expect(engineIndClosed.totalsDeltaPts).toBe(0);
  });

  it("applies spread-tempered negative totals/passing deltas and PROE suppression for windy outdoor games without altering 22 streamCalls", () => {
    const cleMembers = Array.from({ length: 50 }, (_, i) => ({
      windMph: 18 + (i % 6),
      precipIn: 0.05,
      precipProb: 0.65,
      tempF: 30,
      humidityPct: 80,
    }));
    const cleSignal = buildWeatherNextSignalFromMembers({
      homeTeam: "CLE",
      members: cleMembers,
      forecastInitUtc: "2026-12-07T18:00:00Z",
      source: "weathernext_gen_50m",
    });
    expect(cleSignal.roofStatus).toBe("OUTDOOR");
    expect(cleSignal.layer5Adjustments.weatherZeroedByRoof).toBe(false);
    expect(cleSignal.layer5Adjustments.passEpaDelta).toBeLessThan(0);
    expect(cleSignal.layer5Adjustments.expectedTotalPointsDelta).toBeLessThan(0);
    expect(cleSignal.layer5Adjustments.rushProeShift).toBeLessThan(0);

    const tightEngine = evaluateWeatherNextLayer5Signal({
      homeTeam: "CLE",
      roofType: "OUTDOOR",
      forecastInitUtc: "2026-12-07T18:00:00Z",
      windMeanMph: 20,
      pWindGte15: 0.9,
      pWindGte20: 0.55,
      precipProb: 0.65,
      expectedPrecipIn: 0.05,
      tempRangeF: { p10: 28, p50: 30, p90: 33 },
      humidityPct: { p10: 72, p50: 78, p90: 85 },
      ensembleSpreadMph: 1.5,
    });
    const wideEngine = evaluateWeatherNextLayer5Signal({
      homeTeam: "CLE",
      roofType: "OUTDOOR",
      forecastInitUtc: "2026-12-07T18:00:00Z",
      windMeanMph: 20,
      pWindGte15: 0.9,
      pWindGte20: 0.55,
      precipProb: 0.65,
      expectedPrecipIn: 0.05,
      tempRangeF: { p10: 28, p50: 30, p90: 33 },
      humidityPct: { p10: 72, p50: 78, p90: 85 },
      ensembleSpreadMph: 11.5,
    });

    expect(tightEngine.totalsDeltaPts).toBeLessThan(0);
    expect(tightEngine.passingEpaDelta).toBeLessThan(0);
    expect(Math.abs(wideEngine.totalsDeltaPts)).toBeLessThan(Math.abs(tightEngine.totalsDeltaPts));

    const tempFeedDir = makeTempWorkspace();
    const overlayResult = runMasterSituationalReasoningOverlay({
      familyDeltas: {
        pressure: 0.01,
        weather: 0,
        restFatigue: 0,
        coveragePersonnel: 0.01,
        qbSkillScript: 0.01,
        marketMicrostructure: 0.01,
      },
      marketAnchorProb: 0.52,
      independentEdgeDecision: "PASS",
      provenance: {
        source: "test-weathernext",
        feedPath: join(tempFeedDir, "mind_feed.jsonl"),
      },
      weatherNextLayer5Input: {
        homeTeam: "CLE",
        roofType: "OUTDOOR",
        forecastInitUtc: "2026-12-07T18:00:00Z",
        windMeanMph: 20,
        pWindGte15: 0.9,
        pWindGte20: 0.55,
        precipProb: 0.65,
        expectedPrecipIn: 0.05,
        tempRangeF: { p10: 28, p50: 30, p90: 33 },
        humidityPct: { p10: 72, p50: 78, p90: 85 },
        ensembleSpreadMph: 1.5,
      },
    });

    const baselineResult = runMasterSituationalReasoningOverlay({
      familyDeltas: {
        pressure: 0.01,
        weather: 0,
        restFatigue: 0,
        coveragePersonnel: 0.01,
        qbSkillScript: 0.01,
        marketMicrostructure: 0.01,
      },
      marketAnchorProb: 0.52,
      independentEdgeDecision: "PASS",
      provenance: {
        source: "test-weathernext-base",
        feedPath: join(tempFeedDir, "mind_feed_base.jsonl"),
      },
    });

    expect(overlayResult.streamCalls).toHaveLength(baselineResult.streamCalls.length);
    expect(overlayResult.streamCalls).toHaveLength(27);
    expect(overlayResult.weatherNextLayer5?.totalsDeltaPts).toBe(tightEngine.totalsDeltaPts);
    expect(overlayResult.publishAllowed).toBe(false);
  });

  it("holds WeatherNextHomepageBlock hidden until promo flag and verified 50-member snapshot both clear", () => {
    const dir = makeTempWorkspace();
    const snapshotPath = join(dir, "data", "weather", "weathernext_50m_active_slate.json");

    const sampleSignal = buildWeatherNextSignalFromMembers({
      homeTeam: "SEA",
      forecastInitUtc: "2026-12-07T20:00:00Z",
      source: "weathernext_gen_50m",
      members: Array.from({ length: 50 }, (_, idx) => ({
        windMph: 12 + (idx % 7),
        precipIn: 0.03,
        precipProb: 0.5,
        tempF: 49,
        humidityPct: 84,
      })),
    });

    writeFileSync(
      snapshotPath,
      JSON.stringify({
        verified: false,
        memberCount: 50,
        forecastInitUtc: "2026-12-07T20:00:00Z",
        games: [
          {
            matchup: "DAL @ SEA",
            awayTeam: "DAL",
            homeTeam: "SEA",
            kickoffUtc: "2026-12-08T01:15:00Z",
            signal: sampleSignal,
          },
        ],
      }),
    );

    expect(
      isWeatherNextHomepagePromoLive({ WEATHERNEXT_HOMEPAGE_PROMO_ENABLED: "true" }, [dir]),
    ).toBe(false);
    expect(
      WeatherNextHomepageBlock({ env: { WEATHERNEXT_HOMEPAGE_PROMO_ENABLED: "true" }, searchRoots: [dir] }),
    ).toBeNull();

    writeFileSync(
      snapshotPath,
      JSON.stringify({
        verified: true,
        memberCount: 50,
        forecastInitUtc: "2026-12-07T20:00:00Z",
        games: [
          {
            matchup: "DAL @ SEA",
            awayTeam: "DAL",
            homeTeam: "SEA",
            kickoffUtc: "2026-12-08T01:15:00Z",
            signal: sampleSignal,
          },
        ],
      }),
    );

    expect(isWeatherNextHomepagePromoLive({}, [dir])).toBe(false);
    expect(
      isWeatherNextHomepagePromoLive({ WEATHERNEXT_HOMEPAGE_PROMO_ENABLED: "true" }, [dir]),
    ).toBe(true);

    const { container } = render(
      WeatherNextHomepageBlock({
        env: { WEATHERNEXT_HOMEPAGE_PROMO_ENABLED: "true" },
        searchRoots: [dir],
      }) as JSX.Element,
    );
    const promo = container.querySelector('[data-testid="weathernext-homepage-promo"]');
    expect(promo).not.toBeNull();
    expect(promo?.textContent).toContain("CC BY 4.0");
    expect(promo?.textContent).toContain("DAL @ SEA");
    expect(promo?.querySelector('a[href="/weather"]')).not.toBeNull();
  });

  it("renders /weather showcase with main landmark, CC BY 4.0 experimental notice, Week 13 ASOS verification, and zero picks or checkout CTAs", async () => {
    const { container } = render(await WeatherPage());
    const main = container.querySelector("main#main-content");
    expect(main).not.toBeNull();

    const text = main?.textContent ?? "";
    expect(text).toContain("CC BY 4.0");
    expect(text).toContain("Google DeepMind WeatherNext");
    expect(text.toLowerCase()).toContain("experimental");
    expect(text).toContain("CIN 10 - CLE 27");
    expect(text).toContain("KBKL");
    expect(text).toContain("32-Stadium Roof Governance Matrix");

    expect(main?.querySelector('a[href="/pricing"]')).toBeNull();
    expect(main?.querySelector('a[href="/packages"]')).toBeNull();
    expect(text).not.toMatch(/\b\d{2}\/100\b/);
    expect(text).not.toMatch(/confidence/i);
  });
});
