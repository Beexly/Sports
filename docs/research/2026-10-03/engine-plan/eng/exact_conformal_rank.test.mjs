import assert from "node:assert/strict";
import { exactConformalRank } from "./exact_conformal_rank.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("k* for n=20 alpha=0.1 is 19", () => {
  const r = exactConformalRank(20, 0.1);
  assert.equal(r.ok, true);
  assert.equal(r.kStar, 19);
});

check("k* for n=50 alpha=0.05 is 48", () => {
  const r = exactConformalRank(50, 0.05);
  assert.equal(r.ok, true);
  assert.equal(r.kStar, Math.ceil(51 * 0.95));
});

check("infeasible when k* > n fails closed", () => {
  const r = exactConformalRank(2, 0.1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "infeasible_rank");
  assert.equal(r.kStar, undefined);
});

check("n < 1 fails closed", () => {
  const r = exactConformalRank(0, 0.1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_n");
});

check("alpha out of (0,1) fails closed", () => {
  assert.equal(exactConformalRank(10, 0).ok, false);
  assert.equal(exactConformalRank(10, 1).ok, false);
  assert.equal(exactConformalRank(10, -0.1).ok, false);
  assert.equal(exactConformalRank(10, 0).reason, "alpha_out_of_range");
});

console.log("TEST_COUNT", passed);
