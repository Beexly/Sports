import { classConditionalCpSet } from "./class_conditional_cp_set.mjs";
import assert from "node:assert/strict";

function testHappyPath() {
  const r = classConditionalCpSet([0.1, 0.8, 0.05, 0.05], [0.3, 0.2, 0.4, 0.1]);
  assert.equal(r.ok, true);
  assert.deepEqual(r.set, [1]); // 0.8 >= 1-0.2=0.8, others fail
}

function testEmptySetPossible() {
  const r = classConditionalCpSet([0.1, 0.1, 0.1, 0.1], [0.1, 0.1, 0.1, 0.1]);
  assert.equal(r.ok, true);
  assert.deepEqual(r.set, []);
}

function testFailClosedBadProbs() {
  const r = classConditionalCpSet([0.5, 1.5], [0.2, 0.2]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "prob_not_unit_interval_finite");
}

function testFailClosedMismatch() {
  const r = classConditionalCpSet([0.5, 0.5], [0.2]);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "qHats_length_mismatch");
}

function testBoundary() {
  const r = classConditionalCpSet([0.5], [0.5]);
  assert.equal(r.ok, true);
  assert.deepEqual(r.set, [0]); // 0.5 >= 1-0.5
}

testHappyPath();
testEmptySetPossible();
testFailClosedBadProbs();
testFailClosedMismatch();
testBoundary();
console.log("class_conditional_cp_set tests passed");
