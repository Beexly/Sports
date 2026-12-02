import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  blendTowardEvidence,
  combineParameter,
  computeWeights,
  gradeSelection,
  logChoose,
  logGamma,
  logOddsPool,
  meetsCrossNightConfirmation,
  validateCorpus,
} from "../index.js";

describe("Wave 2 un-orphaned pure prediction-engine index exports", () => {
  it("pools log-odds and validates research weighting", () => {
    const pool = logOddsPool(
      [
        { source: "s1", prob: 0.62, weight: 1 },
        { source: "s2", prob: 0.66, weight: 1 },
      ],
      1.15,
    );
    assert.equal(pool.n, 2);
    assert.ok(pool.extremized > pool.geometricMeanOfOdds);

    const weighted = computeWeights([
      {
        arxivId: "2604.24723",
        title: "Multivariate Kelly",
        lane: "calibration",
        confidence: 0.96,
        enabled: true,
        parameters: [{ name: "kelly_shrink", value: 0.5 }],
      },
    ]);
    assert.equal(weighted[0]?.weight, 1);
    assert.equal(combineParameter(weighted, "kelly_shrink", 0.25).value, 0.5);
    assert.equal(blendTowardEvidence(0.25, 0.5, 0.5), 0.375);
  });

  it("grades selections, checks numeric kernels, and confirms cross-night discovery", () => {
    const outcome = gradeSelection(
      {
        season: 2026,
        week: 12,
        kickoffUtc: "2026-11-29T18:00:00Z",
        homeTeam: "KC",
        awayTeam: "LV",
        homeScore: 27,
        awayScore: 17,
        closingSpreadHome: -7.5,
        closingTotal: 42.5,
        closingMlHome: -320,
        closingMlAway: 260,
        sourceUrl: "https://example.invalid/box",
      },
      { pickType: "SPREAD", side: "HOME", line: -7.5 },
    );
    assert.equal(outcome, "WIN");
    assert.equal(validateCorpus([]).length, 0);
    assert.ok(Math.abs(Math.exp(logGamma(5)) - 24) < 1e-9);
    assert.ok(Math.abs(Math.exp(logChoose(5, 2)) - 10) < 1e-9);

    const conf = meetsCrossNightConfirmation([
      { pValue: 0.005, discovery: true },
      { pValue: 0.006, discovery: true },
      { pValue: 0.004, discovery: true },
    ]);
    assert.equal(conf.confirmed, true);
  });
});
