import assert from "node:assert/strict";
import { markovConditionalCoverageBound } from "./markov_conditional_coverage_bound.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("eq (9) valid inputs give finite threshold and success prob", () => {
  const r = markovConditionalCoverageBound(0.1, 0.2);
  assert.equal(r.ok, true);
  assert.equal(r.threshold, 1 - 0.1 / 0.2);
  assert.equal(r.successProb, 0.8);
});

check("threshold decreases as alpha increases", () => {
  const a = markovConditionalCoverageBound(0.05, 0.1);
  const b = markovConditionalCoverageBound(0.15, 0.1);
  assert.equal(a.ok && b.ok, true);
  assert.ok(a.threshold > b.threshold);
});

check("alpha out of (0,1) fails closed", () => {
  assert.equal(markovConditionalCoverageBound(0, 0.1).ok, false);
  assert.equal(markovConditionalCoverageBound(1, 0.1).ok, false);
  assert.equal(markovConditionalCoverageBound(-0.1, 0.1).ok, false);
  assert.equal(markovConditionalCoverageBound(1.1, 0.1).ok, false);
});

check("delta out of (0,1) fails closed", () => {
  assert.equal(markovConditionalCoverageBound(0.1, 0).ok, false);
  assert.equal(markovConditionalCoverageBound(0.1, 1).ok, false);
  assert.equal(markovConditionalCoverageBound(0.1, -0.1).ok, false);
  assert.equal(markovConditionalCoverageBound(0.1, 1.1).ok, false);
});

check("non-finite inputs fail closed", () => {
  assert.equal(markovConditionalCoverageBound(Number.NaN, 0.1).ok, false);
  assert.equal(markovConditionalCoverageBound(0.1, Number.POSITIVE_INFINITY).ok, false);
  assert.equal(markovConditionalCoverageBound("0.1", 0.1).ok, false);
  assert.equal(markovConditionalCoverageBound(0.1, null).ok, false);
});

check("boundary near zero delta is valid when finite", () => {
  const r = markovConditionalCoverageBound(0.01, 0.001);
  assert.equal(r.ok, true);
  assert.ok(Number.isFinite(r.threshold));
  assert.ok(r.threshold < 0); // expected for small delta
});

console.log("TEST_COUNT", passed);
