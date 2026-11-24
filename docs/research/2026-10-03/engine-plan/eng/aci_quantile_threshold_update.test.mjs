import { aciQuantileThresholdUpdate } from "./aci_quantile_threshold_update.mjs";
import assert from "node:assert/strict";

function testHappyPath() {
  const r = aciQuantileThresholdUpdate(0.4, 1, 0.1, 0.02);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.q - (0.4 + 0.02 * (1 - 0.1))) < 1e-12);
}

function testFailClosedBadE() {
  const r = aciQuantileThresholdUpdate(0.4, 3, 0.1, 0.02);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "e_not_binary");
}

function testFailClosedBadAlpha() {
  const r = aciQuantileThresholdUpdate(0.4, 0, 0, 0.02);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "alpha_not_in_open_unit_interval");
}

function testFailClosedNegativeEta() {
  const r = aciQuantileThresholdUpdate(0.4, 0, 0.1, -0.01);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "eta_not_nonnegative_finite");
}

function testZeroEta() {
  const r = aciQuantileThresholdUpdate(0.25, 1, 0.05, 0);
  assert.equal(r.ok, true);
  assert.equal(r.q, 0.25);
}

function testCoverageDecreasesThreshold() {
  const r = aciQuantileThresholdUpdate(1.0, 0, 0.1, 0.1);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.q - (1.0 + 0.1 * (0 - 0.1))) < 1e-12);
}

testHappyPath();
testFailClosedBadE();
testFailClosedBadAlpha();
testFailClosedNegativeEta();
testZeroEta();
testCoverageDecreasesThreshold();
console.log("aci_quantile_threshold_update tests passed");
