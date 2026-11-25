import { describe, expect, it } from "vitest";
import {
  computeQbEpaCpoeMatchup,
  QB_EPA_CPOE_FLAG,
  type TrailingQbProfile,
} from "../qb-epa-cpoe.js";

const eliteHomeQb: TrailingQbProfile = {
  teamId: "BUF",
  qbName: "Josh Allen",
  dropbacks: 365,
  passEpaPerPlay: 0.24,
  cpoePctPoints: 3.8,
  rushEpaPerDropback: 0.05,
  sackRate: 0.042,
};

const backupAwayQb: TrailingQbProfile = {
  teamId: "NYJ",
  qbName: "Backup Starter",
  dropbacks: 68,
  passEpaPerPlay: -0.16,
  cpoePctPoints: -2.9,
  rushEpaPerDropback: -0.01,
  sackRate: 0.095,
  isShortSampleBackupSwitch: true,
};

describe("computeQbEpaCpoeMatchup", () => {
  it("defaults to disabled with NULL-NOT-NEUTRAL semantics", () => {
    const res = computeQbEpaCpoeMatchup(eliteHomeQb, backupAwayQb);
    expect(res.enabled).toBe(false);
    expect(res.qbCompositeDiffPerDropback).toBeNull();
    expect(res.gaps[0]).toContain(QB_EPA_CPOE_FLAG);
  });

  it("returns null on sub-25 dropback sample", () => {
    const res = computeQbEpaCpoeMatchup(
      eliteHomeQb,
      { ...backupAwayQb, dropbacks: 14 },
      { enabled: true },
    );
    expect(res.enabled).toBe(true);
    expect(res.qbCompositeDiffPerDropback).toBeNull();
    expect(res.gaps.length).toBe(1);
  });

  it("computes shrunk DAKOTA-style EPA+CPOE differential with 0.58x backup damping", () => {
    const res = computeQbEpaCpoeMatchup(eliteHomeQb, backupAwayQb, { enabled: true });
    expect(res.enabled).toBe(true);
    expect(res.gaps).toEqual([]);
    expect(res.qbCompositeDiffPerDropback!).toBeGreaterThan(0.18);
    expect(res.homeExpectedPointsDelta!).toBeGreaterThan(6.0);
  });
});
