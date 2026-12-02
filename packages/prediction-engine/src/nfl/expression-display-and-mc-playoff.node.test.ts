import test from "node:test";
import assert from "node:assert/strict";
import {
  decayWeightedWalkForwardProjection,
  evaluateSafeDisplayTemplate,
  formatCompactMatchupDigest,
  simulatePlayoffLeverage,
} from "./expression-display-and-mc-playoff.js";

test("simulatePlayoffLeverage computes bounded deterministic seeding swing", () => {
  const res = simulatePlayoffLeverage({
    targetTeam: "DAL",
    standingsCutoffWins: 10,
    targetState: {
      team: "DAL",
      currentWins: 7,
      currentLosses: 5,
      remainingWinProbs: [0.55, 0.6, 0.45, 0.7, 0.5],
    },
    nSims: 4000,
    seed: 20261202,
  });

  assert.equal(res.team, "DAL");
  assert.ok(res.playoffProb >= 0 && res.playoffProb <= 1);
  assert.ok(res.winNextGamePlayoffProb >= res.loseNextGamePlayoffProb);
  assert.ok(res.seedingLeverageDelta > 0);
  assert.ok(res.expectedFinalWins > 7 && res.expectedFinalWins < 12);

  // Paired CRN regression: p0=0.01 must NEVER invert winNext < loseNext or trigger fake fallback
  const lowProb = simulatePlayoffLeverage({
    targetTeam: "KC",
    standingsCutoffWins: 10,
    targetState: {
      team: "KC",
      currentWins: 8,
      currentLosses: 4,
      remainingWinProbs: [0.01, 0.99, 0.99, 0.99, 0.99],
    },
    nSims: 200,
    seed: 0,
  });
  assert.ok(lowProb.winNextGamePlayoffProb >= lowProb.loseNextGamePlayoffProb);
  assert.ok(lowProb.winNextGamePlayoffProb > 0.95);
  assert.ok(lowProb.seedingLeverageDelta >= 0);
});

test("decayWeightedWalkForwardProjection tracks recent trend and computes finite MAE", () => {
  const trend = decayWeightedWalkForwardProjection([12.4, 15.0, 18.2, 21.5, 24.0], 2.5);
  assert.ok(trend.projection > 18 && trend.projection < 24.5);
  assert.ok(trend.walkForwardMae > 0 && Number.isFinite(trend.walkForwardMae));

  const empty = decayWeightedWalkForwardProjection([Number.NaN, Number.POSITIVE_INFINITY]);
  assert.equal(empty.projection, 0);
  assert.equal(empty.walkForwardMae, 0);
});

test("evaluateSafeDisplayTemplate blocks jargon/clinical leaks and formats compact card", () => {
  const card = formatCompactMatchupDigest("DAL", "SEA", 76, 88, 64, 32);
  assert.equal(card, "DAL (76/100) @ SEA (88/100) | Surprise Risk: 64/100 | Playoff Swing: 32%");

  const scrubbed = evaluateSafeDisplayTemplate("Metric: {{secret}} / {{missing}}", {
    secret: "EPA Sinkhorn clinical",
  });
  assert.equal(scrubbed, "Metric: Verified Metric / N/A");

  const splitTokenBypass = evaluateSafeDisplayTemplate("E{{mid}}A / {{a}}{{b}}", {
    mid: "P",
    a: "Sink",
    b: "horn",
  });
  assert.equal(splitTokenBypass, "Verified Metric");
});
