import assert from "node:assert/strict";
import { cprFullConformalPvalue } from "./cpr_full_conformal_pvalue.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("all observed less than candidate gives p=1/(n+1)", () => {
  const r = cprFullConformalPvalue([1, 2, 3], 10);
  assert.equal(r.ok, true);
  assert.equal(r.p, 1 / 4);
  assert.equal(r.count, 0);
});

check("all observed greater or equal gives p=1", () => {
  const r = cprFullConformalPvalue([5, 5, 6], 4);
  assert.equal(r.ok, true);
  assert.equal(r.p, 1);
  assert.equal(r.count, 3);
});

check("partial rank matches printed formula", () => {
  const r = cprFullConformalPvalue([1, 3, 5, 7], 4);
  assert.equal(r.ok, true);
  assert.equal(r.count, 2); // 5 and 7
  assert.equal(r.p, 3 / 5);
});

check("empty observed fails closed", () => {
  const r = cprFullConformalPvalue([], 1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_observed_scores");
  assert.equal(r.p, undefined);
});

check("nonfinite candidate fails closed", () => {
  const r = cprFullConformalPvalue([1, 2], NaN);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_candidate_score");
});

check("nonfinite observed fails closed", () => {
  const r = cprFullConformalPvalue([1, Infinity], 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "nonfinite_observed_score");
});

console.log("passed", passed);
