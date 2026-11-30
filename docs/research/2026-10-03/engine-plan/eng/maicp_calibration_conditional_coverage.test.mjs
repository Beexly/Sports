import { test } from "node:test";
import assert from "node:assert/strict";
import { maicpCalibrationConditionalCoverage } from "./maicp_calibration_conditional_coverage.mjs";

test("maicp valid inputs", () => {
  const r = maicpCalibrationConditionalCoverage(0.1, 0.05);
  assert.equal(r.ok, true);
  assert.equal(r.coverage, 0.9);
  assert.equal(r.successProb, 0.95);
});

test("maicp fail closed invalid alpha", () => {
  assert.equal(maicpCalibrationConditionalCoverage(0, 0.05).ok, false);
  assert.equal(maicpCalibrationConditionalCoverage(1, 0.05).ok, false);
  assert.equal(maicpCalibrationConditionalCoverage(NaN, 0.05).ok, false);
  assert.equal(maicpCalibrationConditionalCoverage(-0.1, 0.05).ok, false);
});

test("maicp fail closed invalid delta", () => {
  assert.equal(maicpCalibrationConditionalCoverage(0.1, 0).ok, false);
  assert.equal(maicpCalibrationConditionalCoverage(0.1, 1).ok, false);
  assert.equal(maicpCalibrationConditionalCoverage(0.1, NaN).ok, false);
});

test("maicp picks settled stay 0", () => {
  const r = maicpCalibrationConditionalCoverage(0.05, 0.01);
  assert.equal(r.ok, true);
  // no side effects on picks
});
