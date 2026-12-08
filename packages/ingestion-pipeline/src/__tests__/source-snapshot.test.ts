import { describe, it, expect } from "vitest";
import { validateSourceObservation } from "@sports/types";
import {
  resolveSnapshotMode,
  snapshotPayloadFor,
  toSourceObservationContract,
} from "../source-snapshot.js";

describe("resolveSnapshotMode", () => {
  it("honors an explicit SOURCE_SNAPSHOT_MODE", () => {
    expect(resolveSnapshotMode({ SOURCE_SNAPSHOT_MODE: "hash-only" })).toBe("hash-only");
    expect(resolveSnapshotMode({ SOURCE_SNAPSHOT_MODE: "db-full" })).toBe("db-full");
  });

  it("defaults to hash-only in production (protect Neon)", () => {
    expect(resolveSnapshotMode({ NODE_ENV: "production" })).toBe("hash-only");
  });

  it("defaults to db-full outside production (debugging)", () => {
    expect(resolveSnapshotMode({ NODE_ENV: "development" })).toBe("db-full");
    expect(resolveSnapshotMode({})).toBe("db-full");
  });

  it("falls back to the env default on an unrecognized value", () => {
    expect(resolveSnapshotMode({ SOURCE_SNAPSHOT_MODE: "weird", NODE_ENV: "production" })).toBe("hash-only");
    expect(resolveSnapshotMode({ SOURCE_SNAPSHOT_MODE: "weird" })).toBe("db-full");
  });
});

describe("snapshotPayloadFor", () => {
  const raw = { a: 1, b: [2, 3], nested: { x: "y" } };

  it("db-full keeps the full payload verbatim", () => {
    expect(snapshotPayloadFor("db-full", raw)).toEqual(raw);
  });

  it("hash-only drops the raw payload, leaving only a small stub", () => {
    const stub = snapshotPayloadFor("hash-only", raw) as Record<string, unknown>;
    expect(stub["_mode"]).toBe("hash-only");
    expect(stub).not.toHaveProperty("a");
    expect(stub).not.toHaveProperty("nested");
    // Stub must be far smaller than a real payload would be.
    expect(JSON.stringify(stub).length).toBeLessThan(JSON.stringify(raw).length + 200);
  });
});

describe("toSourceObservationContract", () => {
  it("projects raw snapshot into @sports/types SourceObservationContract with canonical sha256", () => {
    const obsA = toSourceObservationContract(
      {
        provider: "espn",
        sourceKind: "ODDS_SCORES",
        sport: "NFL",
        externalId: "401873108",
        fetchedAt: new Date("2026-12-08T01:05:00Z"),
        payload: { b: 2, a: 1 },
      },
      {
        observationId: "obs-espn-1",
        eventTime: new Date("2026-12-08T01:00:00Z"),
        observedAt: new Date("2026-12-08T01:04:00Z"),
        sourceRevision: "rev-1",
        env: { NODE_ENV: "production" },
      },
    );
    const obsB = toSourceObservationContract(
      {
        provider: "espn",
        sourceKind: "ODDS_SCORES",
        sport: "NFL",
        externalId: "401873108",
        fetchedAt: new Date("2026-12-08T01:05:00Z"),
        payload: { a: 1, b: 2 },
      },
      {
        observationId: "obs-espn-2",
        eventTime: new Date("2026-12-08T01:00:00Z"),
        observedAt: new Date("2026-12-08T01:04:00Z"),
        sourceRevision: "rev-1",
        env: { NODE_ENV: "production" },
      },
    );
    expect(obsA.storage_mode).toBe("hash-only");
    expect(obsA.payload_hash).toBe(obsB.payload_hash);
    expect(validateSourceObservation(obsA)).toEqual({ ok: true, errors: [] });
  });

  it("throws when observedAt precedes ingestedAt beyond allowed skew invariants", () => {
    expect(() =>
      toSourceObservationContract(
        {
          provider: "espn",
          sourceKind: "ODDS_SCORES",
          externalId: "401873108",
          fetchedAt: new Date("2026-12-08T01:00:00Z"),
          payload: { ok: true },
        },
        {
          observationId: "obs-bad-skew",
          eventTime: new Date("2026-12-08T02:00:00Z"),
          observedAt: new Date("2026-12-08T01:10:00Z"),
          sourceRevision: "rev-1",
        },
      ),
    ).toThrow(/OBSERVED_AFTER_INGESTED_SKEW/);
  });
});
