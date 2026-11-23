import assert from "node:assert/strict";
import { offScore } from "./off_score.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("OFFs for Hgb=14 RET%=1 is 80", () => {
  const r = offScore(14, 1);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.offs - 80) < 1e-12);
  assert.equal(r.eq, "OFFs");
});

check("OFFs for Hgb=15 RET%=0.25 is 120", () => {
  const r = offScore(15, 0.25);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.offs - 120) < 1e-12);
});

check("Hgb <= 0 fails closed", () => {
  const r = offScore(0, 1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_hgb");
  assert.equal(r.offs, undefined);
});

check("RET% > 100 fails closed", () => {
  const r = offScore(14, 101);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_ret_pct");
});

check("non-finite inputs fail closed", () => {
  assert.equal(offScore(NaN, 1).ok, false);
  assert.equal(offScore(14, Infinity).ok, false);
  assert.equal(offScore(-1, 1).reason, "invalid_hgb");
});

console.log("TEST_COUNT", passed);
