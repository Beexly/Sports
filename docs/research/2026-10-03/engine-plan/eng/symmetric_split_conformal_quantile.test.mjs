import { symmetricSplitConformalQuantile } from "./symmetric_split_conformal_quantile.mjs";
import assert from "node:assert/strict";

function testFailClosedEmpty() {
  const r = symmetricSplitConformalQuantile([], 0.1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "empty_calibration");
}

function testFailClosedAlpha() {
  const r = symmetricSplitConformalQuantile([1, 2, 3], 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "alpha_out_of_unit_interval");
}

function testFailClosedNonFinite() {
  const r = symmetricSplitConformalQuantile([1, NaN, 3], 0.1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "non_finite_score");
}

function testFailClosedIndexTooLarge() {
  // n2=2, alpha=0.01 -> ceil((3)*0.99) = ceil(2.97) = 3 > 2
  const r = symmetricSplitConformalQuantile([1, 2], 0.01);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "quantile_index_out_of_range");
}

function testSuccessOrderStatistic() {
  // scores [1,3,2,5,4], n2=5, alpha=0.2
  // m = ceil((5+1)*(0.8)) = ceil(4.8) = 5
  // ordered [1,2,3,4,5], threshold = 5, mu=5/6
  const r = symmetricSplitConformalQuantile([1, 3, 2, 5, 4], 0.2);
  assert.equal(r.ok, true);
  assert.equal(r.threshold, 5);
  assert.equal(r.m, 5);
  assert.equal(r.mu, 5 / 6);
}

function testSuccessSmaller() {
  // n2=10, alpha=0.1 -> m=ceil(11*0.9)=ceil(9.9)=10
  const scores = Array.from({length: 10}, (_, i) => i + 1);
  const r = symmetricSplitConformalQuantile(scores, 0.1);
  assert.equal(r.ok, true);
  assert.equal(r.m, 10);
  assert.equal(r.threshold, 10);
}

const tests = [
  testFailClosedEmpty,
  testFailClosedAlpha,
  testFailClosedNonFinite,
  testFailClosedIndexTooLarge,
  testSuccessOrderStatistic,
  testSuccessSmaller,
];

let passed = 0;
for (const t of tests) {
  t();
  passed++;
}
console.log(`passed ${passed}`);
