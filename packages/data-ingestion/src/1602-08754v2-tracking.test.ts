/**
 * Tests for ./1602-08754v2-tracking (arXiv:1602.08754v2, lane=tracking).
 *
 * ACCEPTANCE GATE: ADOPT crew/stadium debiasing as a GSE preprocessing layer IF the random-effect model improves
 * held-out log-loss by >= 1% over the no-crew baseline AND the crew variance component is significant
 * by likelihood-ratio test (p < 0.05) on the 2024 test season.
 */
import { describe, expect, it } from "vitest";
import * as mod from "./1602-08754v2-tracking";

describe("tracking kinematics (arXiv:1602.08754v2)", () => {
  it("measures Euclidean distance in yards", () => {
    expect(mod.distance({ x: 0, y: 0 }, { x: 3, y: 4 })).toBeCloseTo(5, 10);
    expect(mod.distance({ x: 1, y: 1 }, { x: 1, y: 1 })).toBeCloseTo(0, 10);
    expect(mod.distance({ x: NaN, y: 0 }, { x: 0, y: 0 })).toBeNull();
  });

  it("derives speeds from frames", () => {
    const frames = [
      { x: 0, y: 0 },
      { x: 3, y: 4 },
      { x: 6, y: 8 },
    ];
    expect(mod.speedsFromFrames(frames, 1)).toEqual([5, 5]);
    expect(mod.speedsFromFrames(frames, 0.5)).toEqual([10, 10]);
    expect(mod.speedsFromFrames(frames, 0)).toBeNull();
    expect(mod.speedsFromFrames([{ x: 0, y: 0 }], 1)).toBeNull();
  });

  it("derives accelerations from speeds", () => {
    expect(mod.accelerationsFromSpeeds([5, 5], 1)).toEqual([0]);
    expect(mod.accelerationsFromSpeeds([0, 10], 2)).toEqual([5]);
    expect(mod.accelerationsFromSpeeds([5], 1)).toBeNull();
  });

  it("computes catch-point separation", () => {
    expect(
      mod.separationAtCatch({ x: 0, y: 0 }, [
        { x: 3, y: 4 },
        { x: 10, y: 0 },
      ]),
    ).toBeCloseTo(5, 10);
    expect(mod.separationAtCatch({ x: 0, y: 0 }, [])).toBeNull();
  });

  it("computes van Bommel & Bornn scorekeeper multiplier and exact upstream/downstream round-trip", () => {
    expect(mod.VAN_BOMMEL_POS_AST_SENSITIVITY.PG!).toBeGreaterThan(mod.VAN_BOMMEL_POS_AST_SENSITIVITY.C!);
    const generous = mod.estimateArenaScorekeeperMultiplier({
      homeTeamTotal: 29.0,
      awayTeamTotal: 25.0,
      leagueMeanTeamTotal: 24.0,
      sampleGames: 40,
      priorStrengthGames: 20,
      isHomePlayer: true,
      stat: "AST",
      position: "PG",
    });
    const stingy = mod.estimateArenaScorekeeperMultiplier({
      homeTeamTotal: 19.0,
      awayTeamTotal: 21.0,
      leagueMeanTeamTotal: 24.0,
      sampleGames: 40,
      priorStrengthGames: 20,
      isHomePlayer: true,
      stat: "AST",
      position: "PG",
    });
    const zeroSample = mod.estimateArenaScorekeeperMultiplier({
      homeTeamTotal: 32.0,
      awayTeamTotal: 22.0,
      leagueMeanTeamTotal: 24.0,
      sampleGames: 0,
      priorStrengthGames: 20,
      isHomePlayer: true,
    });
    expect(generous!.effectiveMultiplier).toBeGreaterThan(1.0);
    expect(stingy!.effectiveMultiplier).toBeLessThan(1.0);
    expect(zeroSample!.effectiveMultiplier).toBeCloseTo(1.0, 10);

    const trueRate = mod.debiasBoxScoreStatUpstream(8.5, generous!.effectiveMultiplier)!;
    expect(trueRate).toBeLessThan(8.5);
    expect(mod.reapplyArenaScorekeeperDownstream(trueRate, generous!.effectiveMultiplier)).toBeCloseTo(8.5, 10);
    expect(mod.estimateArenaScorekeeperMultiplier({
      homeTeamTotal: 24,
      awayTeamTotal: 24,
      leagueMeanTeamTotal: 0,
      sampleGames: 10,
      isHomePlayer: true,
    })).toBeNull();
  });
});

