import assert from "node:assert/strict";
import { splitConformalSetMembership } from "./split_conformal_set.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("eq 1 score at or below lambda is in set", () => {
  const r = splitConformalSetMembership(1.5, 2.0);
  assert.equal(r.ok, true);
  assert.equal(r.isInSet, true);
  assert.equal(r.score, 1.5);
});

check("eq 1 score above lambda is not in set", () => {
  const r = splitConformalSetMembership(3.0, 2.0);
  assert.equal(r.ok, true);
  assert.equal(r.isInSet, false);
});

check("eq 1 equal score is in set", () => {
  const r = splitConformalSetMembership(2.0, 2.0);
  assert.equal(r.ok, true);
  assert.equal(r.isInSet, true);
});

check("non-finite score fails closed", () => {
  const r = splitConformalSetMembership(NaN, 1.0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_score");
  assert.equal(r.isInSet, undefined);
});

check("non-finite lambda fails closed", () => {
  const r = splitConformalSetMembership(1.0, Infinity);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_lambda");
});

check("non-number inputs fail closed", () => {
  assert.equal(splitConformalSetMembership("1", 1).ok, false);
  assert.equal(splitConformalSetMembership(1, null).ok, false);
});

console.log("TEST_COUNT", passed);
