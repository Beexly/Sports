import { describe, expect, it } from "vitest";
import {
  BookmakerContaminationError,
  assertZeroBookmakerContaminationPreStage5,
  computeTwoBandConceptReceiverShares,
  evaluateEmpiricalAnchorEdgeParlay,
  isNflRule432OobClockStopWindow,
} from "../sovereign-v61-coach-first-zero-book";

describe("Sovereign V61 True Coach-First Zero-Bookmaker TypeScript Engine", () => {
  it("enforces zero bookmaker contamination pre-Stage 5 and emits deterministic SHA-256 seal", () => {
    const seal1 = assertZeroBookmakerContaminationPreStage5({
      away: "GB",
      home: "LAR",
      week: 12,
      coachProe: 0.042,
    });
    const seal2 = assertZeroBookmakerContaminationPreStage5({
      coachProe: 0.042,
      home: "LAR",
      away: "GB",
      week: 12,
    });
    expect(seal1).toHaveLength(64);
    expect(seal1).toBe(seal2);

    expect(() =>
      assertZeroBookmakerContaminationPreStage5({
        away: "GB",
        nested: { posted_home_spread: -3.0 },
      }),
    ).toThrow(BookmakerContaminationError);
  });

  it("enforces NFL Rule 4-3-2 out-of-bounds clock window strictly inside Q2 <= 120s and Q4 <= 300s", () => {
    expect(isNflRule432OobClockStopWindow(0, 118)).toBe(true);
    expect(isNflRule432OobClockStopWindow(0, 125)).toBe(false);
    expect(isNflRule432OobClockStopWindow(1, 295)).toBe(true);
    expect(isNflRule432OobClockStopWindow(1, 310)).toBe(false);
  });

  it("conserves 2-band concept-conditioned receiver shares across Band A and Band B", () => {
    const res = computeTwoBandConceptReceiverShares(
      [
        {
          name: "Christian Watson",
          position: "WR",
          baseRecPerGame: 4.5,
          adot: 14.2,
          isTopActiveWr: true,
          isInlineTe1Blocking: false,
          isQuestionable: false,
        },
        {
          name: "Josh Jacobs",
          position: "RB",
          baseRecPerGame: 2.8,
          adot: 1.1,
          isTopActiveWr: false,
          isInlineTe1Blocking: false,
          isQuestionable: false,
        },
      ],
      2,
    );
    const sumA = Object.values(res.bandAShortScreenShares).reduce((a, b) => a + b, 0);
    const sumB = Object.values(res.bandBInterDeepShares).reduce((a, b) => a + b, 0);
    expect(sumA).toBeCloseTo(1.0, 9);
    expect(sumB).toBeCloseTo(1.0, 9);
    expect(res.bandBInterDeepShares["Christian Watson"]).toBeGreaterThan(
      res.bandBInterDeepShares["Josh Jacobs"] * 4,
    );
  });

  it("prices Empirical-World Coach-Script Anchor (-310) + Mispriced Edge (-110) two-leg parlays accurately", () => {
    const anchorHits = Array.from({ length: 2000 }, (_, i) => i < 1620); // 81.0%
    const edgeHits = Array.from({ length: 2000 }, (_, i) => i < 1180); // 59.0% positively correlated
    const parlay = evaluateEmpiricalAnchorEdgeParlay({
      anchorLabel: "GB +8.5 Alt Spread",
      anchorAmericanOdds: -310,
      anchorHits,
      edgeLabel: "Blake Corum UNDER 56.5 Rush Yds",
      edgeAmericanOdds: -110,
      edgeHits,
    });
    expect(parlay.passesGate).toBe(true);
    expect(parlay.empiricalWorldJointProb).toBeCloseTo(0.59, 6);
    expect(parlay.expectedRoiPct).toBeGreaterThan(40);
    expect(parlay.jointProbLow90).toBeGreaterThan(parlay.parlayBreakevenProb);
  });
});
