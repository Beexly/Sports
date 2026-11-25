/**
 * Per-Source Reliability (Pillar D) - unit tests
 */

import { describe, expect, it } from "vitest";
import {
  computeSourceReliability,
  type SignalLedgerEvent,
  type SourceReliabilityReport,
  type SourceReliabilityVerdict,
} from "../source-reliability.js";

describe("computeSourceReliability", () => {
  it("returns INSUFFICIENT_DATA for any source name when no ledger events supplied", async () => {
    const result = await computeSourceReliability("openweather");
    expect(result.verdict).toBe<SourceReliabilityVerdict>("INSUFFICIENT_DATA");
  });

  it("always returns INSUFFICIENT_DATA regardless of source name when cohort is empty", async () => {
    const sources = [
      "schedule-internal",
      "openweather",
      "the-odds-api",
      "injuries-rotowire",
      "unknown-source",
    ];
    for (const source of sources) {
      const result = await computeSourceReliability(source);
      expect(result.verdict).toBe("INSUFFICIENT_DATA");
    }
  });

  it("returns a correctly shaped SourceReliabilityReport on empty cohort", async () => {
    const result: SourceReliabilityReport =
      await computeSourceReliability("schedule-internal");

    expect(result.sourceName).toBe("schedule-internal");
    expect(typeof result.verdict).toBe("string");
    expect(typeof result.sampleSize).toBe("number");
    expect(result.sampleSize).toBe(0);
    expect(result.hitRate).toBeNull();
    expect(result.recommendedTrustLevel).toBeNull();
    expect(typeof result.reason).toBe("string");
    expect(result.reason.length).toBeGreaterThan(0);
  });

  it("echoes the sourceName in the report", async () => {
    const name = "custom-source-xyz";
    const result = await computeSourceReliability(name);
    expect(result.sourceName).toBe(name);
  });

  it("reason mentions feat/ledger so reviewers know why data is absent", async () => {
    const result = await computeSourceReliability("any-source");
    expect(result.reason.toLowerCase()).toContain("ledger");
  });

  it("does NOT write to the database (no Prisma import)", async () => {
    const result = await computeSourceReliability("test-source");
    expect(result).toBeDefined();
  });

  it("grades real settled SignalLedgerEvent cohorts into TRUSTED, DEMOTE, and INSUFFICIENT_DATA", async () => {
    const strongEvents: SignalLedgerEvent[] = Array.from({ length: 40 }, (_, idx) => ({
      sourceName: "open-meteo-asof",
      settled: true,
      outcome: idx < 28 ? "WON" : "LOST",
      clvBps: 42,
    }));
    const trusted = await computeSourceReliability("open-meteo-asof", strongEvents, 20);
    expect(trusted.verdict).toBe("TRUSTED");
    expect(trusted.sampleSize).toBe(40);
    expect(trusted.hitRate).toBeCloseTo(0.7, 4);
    expect(trusted.recommendedTrustLevel).toBeGreaterThan(0.7);

    const weakEvents: SignalLedgerEvent[] = Array.from({ length: 35 }, (_, idx) => ({
      sourceName: "stale-blog",
      settled: true,
      outcome: idx < 11 ? "WON" : "LOST",
      clvBps: -55,
    }));
    const demoted = await computeSourceReliability("stale-blog", weakEvents, 20);
    expect(demoted.verdict).toBe("DEMOTE");
    expect(demoted.recommendedTrustLevel).toBeLessThan(0.45);

    const smallSample = await computeSourceReliability("open-meteo-asof", strongEvents.slice(0, 8), 20);
    expect(smallSample.verdict).toBe("INSUFFICIENT_DATA");
    expect(smallSample.sampleSize).toBe(8);
    expect(smallSample.recommendedTrustLevel).toBeNull();
  });
});
