import { describe, expect, it } from "vitest";
import { colleyRatings, masseyRatings, type TeamGame } from "../rankings.js";

describe("Colley and Massey Baseline Ratings (Item P)", () => {
  it("solves exact Colley (2I + D_n - N)r = 1 + 0.5(w - l) on a single game", () => {
    // C = [[3, -1], [-1, 3]], b = [1.5, 0.5] => r_A = 5/8 = 0.625, r_B = 3/8 = 0.375
    const games: TeamGame[] = [
      { home: "BAL", away: "CIN", homeScore: 27, awayScore: 24 },
    ];
    const r = colleyRatings(games);
    expect(r.BAL).toBeCloseTo(0.625, 6);
    expect(r.CIN).toBeCloseTo(0.375, 6);
    expect((r.BAL! + r.CIN!) / 2).toBeCloseTo(0.5, 9);
  });

  it("preserves exact mean 0.5 and strict (0, 1) bounds across unbalanced multi-week schedules", () => {
    // Previously singular or unbounded when C_ii = 2 + n_i was missing n_i + 1
    const schedule: TeamGame[] = [
      { home: "KC", away: "BUF", homeScore: 20, awayScore: 30 },
      { home: "DET", away: "GB", homeScore: 31, awayScore: 20 },
      { home: "BUF", away: "MIA", homeScore: 30, awayScore: 27 },
      { home: "DET", away: "MIN", homeScore: 31, awayScore: 29 },
      { home: "KC", away: "DEN", homeScore: 16, awayScore: 14 },
      { home: "GB", away: "MIA", homeScore: 24, awayScore: 17 },
      { home: "MIN", away: "DEN", homeScore: 23, awayScore: 20 },
    ];
    const r = colleyRatings(schedule);
    const vals = Object.values(r);
    expect(vals.length).toBe(7);
    for (const v of vals) {
      expect(v).toBeGreaterThan(0);
      expect(v).toBeLessThan(1);
    }
    const mean = vals.reduce((acc, v) => acc + v, 0) / vals.length;
    expect(mean).toBeCloseTo(0.5, 9);
    // Undefeated DET (2-0) and BUF (2-0) sit strictly above winless MIA/DEN (0-2)
    expect(r.DET!).toBeGreaterThan(0.65);
    expect(r.BUF!).toBeGreaterThan(0.65);
    expect(r.MIA!).toBeLessThan(0.4);
    expect(r.DEN!).toBeLessThan(0.4);
  });

  it("verifies Colley is margin-free while Massey responds to point differential", () => {
    const closeGames: TeamGame[] = [
      { home: "A", away: "B", homeScore: 21, awayScore: 20 },
      { home: "B", away: "C", homeScore: 21, awayScore: 20 },
      { home: "A", away: "C", homeScore: 21, awayScore: 20 },
    ];
    const blowoutGames: TeamGame[] = [
      { home: "A", away: "B", homeScore: 48, awayScore: 10 },
      { home: "B", away: "C", homeScore: 21, awayScore: 20 },
      { home: "A", away: "C", homeScore: 45, awayScore: 7 },
    ];
    const colleyClose = colleyRatings(closeGames);
    const colleyBlowout = colleyRatings(blowoutGames);
    expect(colleyClose.A).toBeCloseTo(colleyBlowout.A!, 9);
    expect(colleyClose.B).toBeCloseTo(colleyBlowout.B!, 9);
    expect(colleyClose.C).toBeCloseTo(colleyBlowout.C!, 9);

    const masseyClose = masseyRatings(closeGames);
    const masseyBlowout = masseyRatings(blowoutGames);
    expect(masseyBlowout.A! - masseyBlowout.C!).toBeGreaterThan(
      masseyClose.A! - masseyClose.C! + 20,
    );
  });
});
