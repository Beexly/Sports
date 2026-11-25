import { describe, expect, it } from "vitest";
import {
  BK517_FITTED_2025_RIDGE_WEIGHTS,
  OPP_ADJ_EPA_FLAG,
  computeOpponentAdjustedEpaDiff,
} from "../opponent-adjusted-epa-diff.js";
import type { TeamGameEpaSplit } from "../opponent-adjusted-epa.js";

function makeFourTeamSchedule(gamesPerTeam: number): TeamGameEpaSplit[] {
  const rows: TeamGameEpaSplit[] = [];
  const teams = ["DET", "GB", "DAL", "KC"] as const;
  const baseDropback: Record<string, number> = { DET: 0.22, KC: 0.14, GB: 0.04, DAL: -0.18 };
  const baseDefAllowed: Record<string, number> = { DET: -0.10, KC: -0.06, GB: 0.02, DAL: 0.16 };
  const baseRush: Record<string, number> = { DET: 0.06, KC: 0.01, GB: 0.03, DAL: -0.08 };

  for (let w = 0; w < gamesPerTeam; w++) {
    for (let i = 0; i < teams.length; i++) {
      const team = teams[i]!;
      const opp = teams[(i + 1 + (w % 3)) % teams.length]!;
      rows.push({
        team,
        opponent: opp,
        offDropbackPlays: 35,
        offDropbackEpaPerPlay: baseDropback[team]! + baseDefAllowed[opp]! * 0.5,
        offRushPlays: 26,
        offRushEpaPerPlay: baseRush[team]!,
        defDropbackPlays: 34,
        defDropbackEpaPerPlayAllowed: baseDefAllowed[team]! + baseDropback[opp]! * 0.5,
        defRushPlays: 25,
        defRushEpaPerPlayAllowed: -baseRush[team]! * 0.5,
      });
    }
  }
  return rows;
}

describe("computeOpponentAdjustedEpaDiff (BK-529)", () => {
  it("stays disabled by default so MODEL_VERSION remains untouched", () => {
    const schedule = makeFourTeamSchedule(6);
    const res = computeOpponentAdjustedEpaDiff(schedule, "DET", "DAL");
    expect(res.enabled).toBe(false);
    expect(res.dropbackNetDiff).toBeNull();
    expect(res.rushNetDiff).toBeNull();
    expect(res.additiveMarginDeltaPts).toBeNull();
    expect(res.gaps).toContain(`${OPP_ADJ_EPA_FLAG} is off`);
  });

  it("enforces NULL-NOT-NEUTRAL when either team has fewer than minGames", () => {
    const thinSchedule = makeFourTeamSchedule(3);
    const res = computeOpponentAdjustedEpaDiff(thinSchedule, "DET", "DAL", { enabled: true });
    expect(res.enabled).toBe(true);
    expect(res.dropbackNetDiff).toBeNull();
    expect(res.additiveMarginDeltaPts).toBeNull();
    expect(res.gaps.some((g) => g.includes("insufficient sample"))).toBe(true);
  });

  it("enforces NULL-NOT-NEUTRAL when solver cap prevents convergence", () => {
    const schedule = makeFourTeamSchedule(6);
    const res = computeOpponentAdjustedEpaDiff(schedule, "DET", "DAL", {
      enabled: true,
      maxIterations: 1,
      tolerance: 1e-12,
    });
    expect(res.converged).toBe(false);
    expect(res.dropbackNetDiff).toBeNull();
    expect(res.additiveMarginDeltaPts).toBeNull();
    expect(res.gaps.some((g) => g.includes("did not converge"))).toBe(true);
  });

  it("computes positive dropbackNetDiff and additiveMarginDeltaPts for elite vs weak team", () => {
    const schedule = makeFourTeamSchedule(6);
    const res = computeOpponentAdjustedEpaDiff(schedule, "DET", "DAL", {
      enabled: true,
      baselineEloMarginPts: 3.5,
    });
    expect(res.enabled).toBe(true);
    expect(res.converged).toBe(true);
    expect(res.gaps).toEqual([]);
    expect(res.dropbackNetDiff).not.toBeNull();
    expect(res.dropbackNetDiff!).toBeGreaterThan(0.4);
    expect(res.additiveMarginDeltaPts).not.toBeNull();
    expect(res.additiveMarginDeltaPts!).toBeCloseTo(
      (BK517_FITTED_2025_RIDGE_WEIGHTS.eloPredWeight - 1.0) * 3.5 +
        BK517_FITTED_2025_RIDGE_WEIGHTS.dropbackNetWeight * res.dropbackNetDiff! +
        BK517_FITTED_2025_RIDGE_WEIGHTS.rushNetWeight * res.rushNetDiff!,
      10,
    );
  });
});
