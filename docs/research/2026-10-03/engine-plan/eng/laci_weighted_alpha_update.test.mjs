import { laciWeightedAlphaUpdate } from "./laci_weighted_alpha_update.mjs";
import assert from "node:assert/strict";

function testHappyPath() {
  const r = laciWeightedAlphaUpdate(0.1, 0.05, 0.02, [0, 1, 0], [0.01, 0.05, 0.02]);
  assert.equal(r.ok, true);
  assert.ok(Number.isFinite(r.alpha));
  assert.ok(r.weightedErr > 0 && r.weightedErr < 1);
}

function testFailClosedEmpty() {
  const r = laciWeightedAlphaUpdate(0.1, 0.05, 0.02, [], []);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "errs_or_local_errors_invalid");
}

function testFailClosedBadErr() {
  const r = laciWeightedAlphaUpdate(0.1, 0.05, 0.02, [0, 2], [0.01, 0.01]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "err_not_binary");
}

function testFailClosedNegativeLE() {
  const r = laciWeightedAlphaUpdate(0.1, 0.05, 0.02, [0, 1], [0.01, -0.1]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "local_error_not_nonnegative_finite");
}

function testFailClosedZeroDenom() {
  const r = laciWeightedAlphaUpdate(0.1, 0.05, 0.02, [0, 1], [0, 0]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "weight_denom_zero_or_nonfinite");
}

function testFailClosedBadTarget() {
  const r = laciWeightedAlphaUpdate(0.1, 0, 0.02, [1], [0.1]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "target_alpha_not_in_open_unit_interval");
}

testHappyPath();
testFailClosedEmpty();
testFailClosedBadErr();
testFailClosedNegativeLE();
testFailClosedZeroDenom();
testFailClosedBadTarget();
console.log("laci_weighted_alpha_update tests passed: 6");
