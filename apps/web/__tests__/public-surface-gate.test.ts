import { afterEach, describe, expect, it } from "vitest";
import { isContestsPublic, isStatsPublic } from "@/lib/launch/public-surface-gate";

const KEYS = ["STATS_PUBLIC", "CONTESTS_PUBLIC"] as const;

afterEach(() => {
  for (const k of KEYS) delete process.env[k];
});

describe("isStatsPublic", () => {
  it("defaults open", () => {
    delete process.env.STATS_PUBLIC;
    expect(isStatsPublic()).toBe(true);
  });
  it("explicit opt-in true stays open", () => {
    process.env.STATS_PUBLIC = "true";
    expect(isStatsPublic()).toBe(true);
  });
  it("honors falsey kill-switch", () => {
    process.env.STATS_PUBLIC = "false";
    expect(isStatsPublic()).toBe(false);
    process.env.STATS_PUBLIC = "0";
    expect(isStatsPublic()).toBe(false);
  });
});

describe("isContestsPublic", () => {
  it("defaults dark", () => {
    delete process.env.CONTESTS_PUBLIC;
    expect(isContestsPublic()).toBe(false);
  });
  it("opt-in true", () => {
    process.env.CONTESTS_PUBLIC = "true";
    expect(isContestsPublic()).toBe(true);
  });
  it("rejects falsey", () => {
    process.env.CONTESTS_PUBLIC = "false";
    expect(isContestsPublic()).toBe(false);
  });
});
