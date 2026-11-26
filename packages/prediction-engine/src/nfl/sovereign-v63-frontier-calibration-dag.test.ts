import { describe, expect, it } from "vitest";
import {
  evaluateFailClosedDecisionDag,
  computeCrupiTentoriAndNewsShrinkage,
  planEvpiEvidence,
  computeSaerensEmLabelShift,
  computeNonTransitiveMatchupPreference,
  computeSuperiorScoringAndGmoPool,
  evaluateSovereignV63FrontierCalibrationAndDag,
} from "./sovereign-v63-frontier-calibration-dag.js";
import { runMasterSituationalReasoningOverlay } from "./master-situational-reasoning-aggregator.js";

describe("Sovereign V63 Frontier Calibration, Non-Transitive Preference & Fail-Closed DAG", () => {
  it("halts downstream DAG nodes automatically when upstream abstains", () => {
    const dag = evaluateFailClosedDecisionDag(
      [
        { id: "stage0", status: "CRITICAL_BLOCK", probs: [0.9, 0.1] },
        { id: "stage1", status: "READY", probs: [0.8, 0.2] },
        { id: "stage2", status: "READY", probs: [0.7, 0.3] },
      ],
      [
        { from: "stage0", to: "stage1" },
        { from: "stage1", to: "stage2" },
      ],
    );
    expect(dag.anyHalted).toBe(true);
    expect(dag.haltedOrAbstainedNodes).toContain("stage1");
    expect(dag.haltedOrAbstainedNodes).toContain("stage2");
  });

  it("computes Crupi-Tentori shrinkage, EVPI ranking, Saerens EM, and non-transitive cycles", () => {
    const news = computeCrupiTentoriAndNewsShrinkage(0.55, 0.80, 0.55);
    expect(news.crupiTentoriZ).toBeGreaterThan(0.5);
    expect(news.shrunkPosteriorProb).toBeGreaterThan(0.55);
    expect(news.shrunkPosteriorProb).toBeLessThan(0.80);

    const evpi = planEvpiEvidence(0.54, [
      { id: "low", label: "Low", cost: 1, probPositive: 0.5, probIfPositive: 0.55, probIfNegative: 0.53 },
      { id: "qb1", label: "QB1 Active", cost: 0.2, probPositive: 0.4, probIfPositive: 0.72, probIfNegative: 0.42 },
    ]);
    expect(evpi.topCheckId).toBe("qb1");

    const em = computeSaerensEmLabelShift(0.48, [0.56, 0.62, 0.71, 0.58]);
    expect(em.estimatedTargetPriorPi).toBeGreaterThan(0.48);

    const uA = [1.0, 0.2, 0.1, 0.0, 0.1, -0.1];
    const uB = [-0.5, 0.2, 0.1, -0.866, 0.1, -0.1];
    const uC = [-0.5, 0.2, 0.1, 0.866, 0.1, -0.1];
    expect(computeNonTransitiveMatchupPreference(uA, uB).probHomeBeatsAway).toBeGreaterThan(0.65);
    expect(computeNonTransitiveMatchupPreference(uB, uC).probHomeBeatsAway).toBeGreaterThan(0.65);
    expect(computeNonTransitiveMatchupPreference(uC, uA).probHomeBeatsAway).toBeGreaterThan(0.65);

    const pool = computeSuperiorScoringAndGmoPool([0.60, 0.64, 0.58], 38, 56);
    expect(pool.gmoPooledProb).toBeGreaterThan(0.58);
    expect(pool.smallSampleTrustPassed).toBe(true);
  });

  it("integrates Stream 15O into Master Situational Aggregator pre-shrinkage and blocks halted DAGs", () => {
    const res = runMasterSituationalReasoningOverlay({
      familyDeltas: { qbSkillScript: 0.02 },
      marketAnchorProb: 0.54,
      independentEdgeDecision: "SPEAK",
      sovereignV63Input: {
        nodes: [
          { id: "s0", status: "CRITICAL_BLOCK", probs: [0.9, 0.1] },
          { id: "s1", status: "READY", probs: [0.8, 0.2] },
        ],
        edges: [{ from: "s0", to: "s1" }],
        priorProb: 0.54,
        newsShockProb: 0.70,
        uAwayTactical: [0.3, 0.6, 0.7, 0.1, 0.05, 0.12],
        uHomeTactical: [0.24, 0.7, 0.62, -0.05, 0.02, 0.04],
        qbStartsWithTeam: 14,
        teamGamesPlayed: 11,
      },
    });
    expect(res.sovereignV63Result?.dagHalted).toBe(true);
    expect(res.publishAllowed).toBe(false);
    expect(
      res.streamCalls.find((c) => c.stream === "15O:evaluateSovereignV63FrontierCalibrationAndDag")?.called,
    ).toBe(true);

    const direct = evaluateSovereignV63FrontierCalibrationAndDag({
      nodes: [{ id: "s0", status: "READY", probs: [0.85, 0.15] }],
      edges: [],
      priorProb: 0.54,
      newsShockProb: 0.66,
      uAwayTactical: [0.3, 0.6, 0.7, 0.1, 0.05, 0.12],
      uHomeTactical: [0.24, 0.7, 0.62, -0.05, 0.02, 0.04],
      qbStartsWithTeam: 16,
      teamGamesPlayed: 11,
    });
    expect(direct.dagHalted).toBe(false);
  });
});
