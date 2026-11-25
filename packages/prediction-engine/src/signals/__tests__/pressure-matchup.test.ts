import { describe, expect, it } from "vitest";
import {
  computePressureMatchup,
  PRESSURE_MATCHUP_FLAG,
  type TrenchSideProfile,
} from "../pressure-matchup.js";

const eliteHome: TrenchSideProfile = {
  teamId: "DET",
  passBlockDropbacks: 340,
  pressuresAllowed: 88,
  passRushDropbacks: 355,
  pressuresGenerated: 148,
  weakLinkOlWinRate: 0.78,
  defStrainIndex: 0.58,
  silentCountLateClockShare: 0.02,
};

const leakyAway: TrenchSideProfile = {
  teamId: "CHI",
  passBlockDropbacks: 330,
  pressuresAllowed: 138,
  passRushDropbacks: 340,
  pressuresGenerated: 96,
  weakLinkOlWinRate: 0.56,
  defStrainIndex: 0.39,
  silentCountLateClockShare: 0.24,
};

describe("computePressureMatchup", () => {
  it("defaults to disabled with NULL-NOT-NEUTRAL semantics", () => {
    const res = computePressureMatchup(eliteHome, leakyAway);
    expect(res.enabled).toBe(false);
    expect(res.netHomeCleanPocketEdge).toBeNull();
    expect(res.gaps[0]).toContain(PRESSURE_MATCHUP_FLAG);
  });

  it("refuses thin dropback samples rather than inventing neutral 0", () => {
    const res = computePressureMatchup(
      { ...eliteHome, passBlockDropbacks: 12 },
      leakyAway,
      { enabled: true },
    );
    expect(res.enabled).toBe(true);
    expect(res.netHomeCleanPocketEdge).toBeNull();
    expect(res.gaps.length).toBeGreaterThan(0);
  });

  it("computes positive clean-pocket differential for elite home trench + dome cadence edge", () => {
    const res = computePressureMatchup(eliteHome, leakyAway, { enabled: true });
    expect(res.enabled).toBe(true);
    expect(res.gaps).toEqual([]);
    expect(res.netHomeCleanPocketEdge).not.toBeNull();
    expect(res.netHomeCleanPocketEdge!).toBeGreaterThan(0.08);
    expect(res.homeExpectedPointsDelta!).toBeGreaterThan(1.4);
  });
});
