import { hardCoverageExcessCost } from "./hard_coverage_excess_cost.mjs";
import assert from "node:assert/strict";

function testHappyPath() {
  const r = hardCoverageExcessCost(12.5, 10, 1.0);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.excess - 2.5) < 1e-12);
}

function testFailClosedBadSum() {
  const r = hardCoverageExcessCost(-1, 10, 1.0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "sum_mu_not_nonnegative_finite");
}

function testFailClosedBadT() {
  const r = hardCoverageExcessCost(10, 0, 1.0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "T_not_positive_integer");
}

function testFailClosedBadJ() {
  const r = hardCoverageExcessCost(10, 5, -0.1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "j_alpha_not_nonnegative_finite");
}

function testZeroExcess() {
  const r = hardCoverageExcessCost(5, 5, 1.0);
  assert.equal(r.ok, true);
  assert.equal(r.excess, 0);
}

testHappyPath();
testFailClosedBadSum();
testFailClosedBadT();
testFailClosedBadJ();
testZeroExcess();
console.log("hard_coverage_excess_cost tests passed");
