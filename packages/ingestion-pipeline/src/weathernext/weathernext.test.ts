/**
 * WeatherNext unit tests — aggregation math, roof gating, staleness,
 * pipeline batching/caching/failure degradation, venue table, resampling.
 * No network: every source here is synthetic.
 */

import { describe, expect, it } from "vitest";

import {
  aggregateEnsembleWindow,
  distribution,
  hourWeight,
  HOUR_WEIGHTS,
} from "./aggregate.js";
import { InitTimeForecastCache } from "./cache.js";
import { runWeatherNextPipeline } from "./pipeline.js";
import { buildWeatherNextSignal } from "./signal.js";
import {
  resampleHourly,
  type WeatherNextSource,
} from "./sources.js";
import type { EnsembleForecast, EnsembleHour } from "./types.js";
import { NFL_VENUES, venueForTeam } from "./venues.js";

const KICKOFF = "2026-12-06T18:00:00.000Z";
const INIT = "2026-12-06T12:00:00.000Z";
const NOW = "2026-12-06T17:00:00.000Z";

/** Build an hourly forecast from per-member, per-hour wind values. */
function makeForecast(
  team: string,
  wind: readonly (readonly number[])[],
  opts: {
    init?: string;
    precip?: readonly (readonly number[])[];
    tempBase?: number;
  } = {},
): EnsembleForecast {
  const venue = venueForTeam(team);
  if (!venue) throw new Error(`unknown team ${team}`);
  const kickoffMs = new Date(KICKOFF).getTime();
  const memberCount = wind.length;
  const hourCount = wind[0]?.length ?? 0;
  const hours: EnsembleHour[] = [];
  for (let h = 0; h < hourCount; h += 1) {
    hours.push({
      validTimeUtc: new Date(kickoffMs + h * 3_600_000).toISOString(),
      members: Array.from({ length: memberCount }, (_, m) => ({
        windMph: wind[m]?.[h] ?? 0,
        precipMmPerHour: opts.precip?.[m]?.[h] ?? 0,
        tempF: (opts.tempBase ?? 40) + m,
        humidityPct: 50,
      })),
    });
  }
  return {
    sourceId: "test-source",
    initTimeUtc: opts.init ?? INIT,
    initTimeApproximate: false,
    venue,
    memberCount,
    hours,
  };
}

describe("hour weights", () => {
  it("weights the kickoff hour most and decays", () => {
    expect(hourWeight(0)).toBe(1.0);
    expect(HOUR_WEIGHTS).toEqual([1.0, 0.85, 0.7, 0.55]);
    expect(hourWeight(3)).toBeLessThan(hourWeight(0));
  });
});

describe("distribution", () => {
  it("computes mean and interpolated percentiles", () => {
    const d = distribution([10, 20, 30, 40]);
    expect(d.mean).toBe(25);
    expect(d.p50).toBe(25);
    expect(d.p10).toBeCloseTo(13, 6);
    expect(d.p90).toBeCloseTo(37, 6);
    expect(d.spread).toBeCloseTo(24, 6);
  });
});

describe("aggregateEnsembleWindow", () => {
  // Hand-computed fixture. Weights [1, .85, .7, .55], sum 3.1.
  //  m0 wind [10,10,10,10] -> 10.0000, peak 10
  //  m1 wind [20,20,20,20] -> 20.0000, peak 20
  //  m2 wind [16,18,20,22] -> 57.4/3.1 = 18.5161, peak 22
  //  m3 wind [0,30,0,30]   -> 42.0/3.1 = 13.5484, peak 30
  const wind = [
    [10, 10, 10, 10],
    [20, 20, 20, 20],
    [16, 18, 20, 22],
    [0, 30, 0, 30],
  ];
  const precip = [
    [0, 0, 0, 0],
    [0.1, 0.1, 0.1, 0.1],
    [0, 0, 0, 0],
    [1, 0, 0, 0],
  ];

  it("matches hand-computed window statistics", () => {
    const agg = aggregateEnsembleWindow(makeForecast("CLE", wind, { precip }), KICKOFF);
    expect(agg.memberCount).toBe(4);
    expect(agg.windMph.mean).toBeCloseTo(15.5161, 3);
    expect(agg.windMph.p50).toBeCloseTo(16.0323, 3);
    expect(agg.windMph.p10).toBeCloseTo(11.0645, 3);
    expect(agg.windMph.p90).toBeCloseTo(19.5548, 3);
    expect(agg.windMph.spread).toBeCloseTo(8.4903, 3);
    expect(agg.probWindGe15).toBeCloseTo(0.5, 6);
    expect(agg.probWindGe20).toBeCloseTo(0.25, 6);
    expect(agg.peakWindMph.p50).toBeCloseTo(21, 6);
    expect(agg.probPrecip).toBeCloseTo(0.5, 6);
    expect(agg.precipAccumMeanMm).toBeCloseTo(0.35, 6);
    expect(agg.precipAccumP90Mm).toBeCloseTo(0.82, 3);
    expect(agg.tempMeanF).toBeCloseTo(41.5, 6);
    expect(agg.tempMinF).toBe(40);
    expect(agg.tempMaxF).toBe(43);
    expect(agg.humidityMeanPct).toBeCloseTo(50, 6);
  });

  it("throws CoverageError when a window hour is absent", () => {
    const short = makeForecast("CLE", [
      [10, 10, 10],
      [12, 12, 12],
    ]);
    expect(() => aggregateEnsembleWindow(short, KICKOFF)).toThrowError(/does not cover/);
  });
});

describe("buildWeatherNextSignal roof gating", () => {
  it("zeroes a dome venue and nulls temperature", () => {
    const signal = buildWeatherNextSignal({
      game: { gameId: "g1", homeTeam: "DET", kickoffUtc: KICKOFF },
      venue: venueForTeam("DET"),
      forecast: makeForecast("DET", [
        [30, 30, 30, 30],
        [35, 35, 35, 35],
      ]),
      nowUtc: NOW,
    });
    expect(signal.status).toBe("ok");
    expect(signal.roofGate).toBe("zeroed_dome");
    expect(signal.windMph?.mean).toBe(0);
    expect(signal.probWindGe20).toBe(0);
    expect(signal.probPrecip).toBe(0);
    expect(signal.tempMeanF).toBeNull();
  });

  it("flags a retractable roof as pending and drops confidence", () => {
    const members = Array.from({ length: 40 }, () => [10, 10, 10, 10]);
    const signal = buildWeatherNextSignal({
      game: { gameId: "g2", homeTeam: "DAL", kickoffUtc: KICKOFF },
      venue: venueForTeam("DAL"),
      forecast: makeForecast("DAL", members),
      nowUtc: NOW,
    });
    expect(signal.status).toBe("ok");
    expect(signal.roofGate).toBe("retractable_unconfirmed");
    expect(signal.roofReportPending).toBe(true);
    expect(signal.windMph?.mean).toBeCloseTo(10, 6);
    // Zero spread + 40 members would be "high"; retractable pending drops it.
    expect(signal.confidence).toBe("moderate");
  });

  it("gives high confidence to a tight, deep open-air ensemble", () => {
    const members = Array.from({ length: 40 }, () => [10, 10, 10, 10]);
    const signal = buildWeatherNextSignal({
      game: { gameId: "g3", homeTeam: "CLE", kickoffUtc: KICKOFF },
      venue: venueForTeam("CLE"),
      forecast: makeForecast("CLE", members),
      nowUtc: NOW,
    });
    expect(signal.confidence).toBe("high");
    expect(signal.roofGate).toBe("none");
  });
});

describe("buildWeatherNextSignal failure contract", () => {
  it("marks an old forecast stale, attaches the init, and carries no numbers", () => {
    const signal = buildWeatherNextSignal({
      game: { gameId: "g4", homeTeam: "CLE", kickoffUtc: KICKOFF },
      venue: venueForTeam("CLE"),
      forecast: makeForecast("CLE", [[10, 10, 10, 10]], { init: "2026-12-05T20:00:00.000Z" }),
      nowUtc: NOW, // init is 21h old here
      maxInitAgeHours: 12,
    });
    expect(signal.status).toBe("stale");
    expect(signal.forecastInitTimeUtc).toBe("2026-12-05T20:00:00.000Z");
    expect(signal.forecastAgeHours).toBeCloseTo(21, 1);
    expect(signal.windMph).toBeNull();
    expect(signal.probWindGe15).toBeNull();
    expect(signal.reason).toMatch(/refusing to reuse old numbers/);
  });

  it("marks a failed pull missing with the failure reason", () => {
    const signal = buildWeatherNextSignal({
      game: { gameId: "g5", homeTeam: "CLE", kickoffUtc: KICKOFF },
      venue: venueForTeam("CLE"),
      forecast: null,
      failureReason: "BigQuery HTTP 403",
      nowUtc: NOW,
    });
    expect(signal.status).toBe("missing");
    expect(signal.reason).toContain("BigQuery HTTP 403");
    expect(signal.windMph).toBeNull();
  });

  it("marks incomplete window coverage missing", () => {
    const signal = buildWeatherNextSignal({
      game: { gameId: "g6", homeTeam: "CLE", kickoffUtc: KICKOFF },
      venue: venueForTeam("CLE"),
      forecast: makeForecast("CLE", [[10, 10, 10]]),
      nowUtc: NOW,
    });
    expect(signal.status).toBe("missing");
    expect(signal.reason).toMatch(/does not cover/);
  });

  it("rejects a forecast initialized after kickoff", () => {
    const signal = buildWeatherNextSignal({
      game: { gameId: "g7", homeTeam: "CLE", kickoffUtc: KICKOFF },
      venue: venueForTeam("CLE"),
      forecast: makeForecast("CLE", [[10, 10, 10, 10]], { init: "2026-12-06T19:00:00.000Z" }),
      nowUtc: "2026-12-06T19:30:00.000Z",
      maxInitAgeHours: 100,
    });
    expect(signal.status).toBe("stale");
    expect(signal.reason).toMatch(/after kickoff/);
  });
});

describe("venue table", () => {
  it("covers all 32 teams with sane coordinates and roof counts", () => {
    expect(NFL_VENUES).toHaveLength(32);
    const byRoof = { open: 0, dome: 0, retractable: 0 };
    for (const v of NFL_VENUES) {
      byRoof[v.roof] += 1;
      expect(v.lat).toBeGreaterThan(24);
      expect(v.lat).toBeLessThan(50);
      expect(v.lon).toBeGreaterThan(-125);
      expect(v.lon).toBeLessThan(-66);
    }
    expect(byRoof).toEqual({ open: 21, dome: 6, retractable: 5 });
    expect(venueForTeam("CLE")?.stadium).toBe("Huntington Bank Field");
    expect(venueForTeam("CLE")?.lat).toBeCloseTo(41.5061, 4);
    expect(venueForTeam("XXX")).toBeNull();
  });
});

describe("resampleHourly", () => {
  it("interpolates state variables and spreads precipitation across the step", () => {
    const rows = [
      { team: "CLE", validTimeUtc: "2026-12-06T18:00:00.000Z", member: 0, windMph: 10, tempF: 40, humidityPct: 60, precipMmPerStep: 6 },
      { team: "CLE", validTimeUtc: "2026-12-07T00:00:00.000Z", member: 0, windMph: 22, tempF: 46, humidityPct: 66, precipMmPerStep: 0 },
    ];
    const hours = resampleHourly(rows);
    expect(hours).toHaveLength(7);
    const at21 = hours[3]?.members[0];
    expect(at21?.windMph).toBeCloseTo(16, 6);
    expect(at21?.tempF).toBeCloseTo(43, 6);
    expect(at21?.precipMmPerHour).toBeCloseTo(1, 6);
  });
});

class FakeSource implements WeatherNextSource {
  readonly id = "fake-source";
  initCalls = 0;
  batchCalls = 0;
  failBatch = false;
  failInit = false;

  async latestInitTime(): Promise<string> {
    this.initCalls += 1;
    if (this.failInit) throw new Error("init endpoint down");
    return INIT;
  }

  async fetchBatch(
    _init: string,
    venues: readonly { team: string }[],
  ): Promise<ReadonlyMap<string, EnsembleForecast>> {
    this.batchCalls += 1;
    if (this.failBatch) throw new Error("batch pull exploded");
    const out = new Map<string, EnsembleForecast>();
    for (const v of venues) {
      out.set(v.team, makeForecast(v.team, [[12, 14, 16, 18], [11, 13, 15, 17]]));
    }
    return out;
  }
}

const GAMES = [
  { gameId: "cle-game", homeTeam: "CLE", kickoffUtc: KICKOFF },
  { gameId: "buf-game", homeTeam: "BUF", kickoffUtc: KICKOFF },
  { gameId: "det-game", homeTeam: "DET", kickoffUtc: KICKOFF },
];

describe("runWeatherNextPipeline", () => {
  it("batches all venues into ONE pull per cycle and caches by init", async () => {
    const source = new FakeSource();
    const cache = new InitTimeForecastCache(null);
    const first = await runWeatherNextPipeline(GAMES, { source, cache, nowUtc: NOW });
    expect(source.batchCalls).toBe(1);
    expect(first.batchPulls).toBe(1);
    expect(first.cacheHit).toBe(false);
    expect(first.signals.get("cle-game")?.status).toBe("ok");
    expect(first.signals.get("det-game")?.roofGate).toBe("zeroed_dome");

    const second = await runWeatherNextPipeline(GAMES, { source, cache, nowUtc: NOW });
    expect(source.batchCalls).toBe(1); // unchanged — cache served the cycle
    expect(second.batchPulls).toBe(0);
    expect(second.cacheHit).toBe(true);
    expect(second.signals.get("buf-game")?.status).toBe("ok");
  });

  it("degrades every game to MISSING when the pull fails — and does not throw", async () => {
    const source = new FakeSource();
    source.failBatch = true;
    const result = await runWeatherNextPipeline(GAMES, { source, nowUtc: NOW });
    for (const g of GAMES) {
      const s = result.signals.get(g.gameId);
      expect(s?.status).toBe("missing");
      expect(s?.windMph).toBeNull();
      expect(s?.reason).toMatch(/batch pull exploded/);
    }
  });

  it("degrades every game to MISSING when the init lookup fails", async () => {
    const source = new FakeSource();
    source.failInit = true;
    const result = await runWeatherNextPipeline(GAMES, { source, nowUtc: NOW });
    expect(result.initTimeUtc).toBeNull();
    expect(result.signals.get("cle-game")?.status).toBe("missing");
  });
});
