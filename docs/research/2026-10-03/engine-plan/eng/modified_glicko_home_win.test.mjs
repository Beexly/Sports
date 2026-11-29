import assert from "node:assert/strict";
import { modifiedGlickoHomeWin } from "./modified_glicko_home_win.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("eq 10 equal teams no order effects p=1/3 when betas=0", () => {
  const r = modifiedGlickoHomeWin(0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.p - 1/3) < 1e-12);
  assert.equal(r.eq, "10");
});

check("eq 10 strong home advantage", () => {
  const r = modifiedGlickoHomeWin(0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0);
  assert.equal(r.ok, true);
  assert.ok(r.p > 0.6 && r.p < 0.7);
});

check("x_ij not binary fails closed", () => {
  const r = modifiedGlickoHomeWin(0, 0, 0.5, 0, 0, 0, 0, 0, 0, 0, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "x_ij_not_binary");
});

check("non-finite theta fails closed", () => {
  const r = modifiedGlickoHomeWin(Number.NaN, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "non_finite_argument");
});

check("neutral venue x=0 ignores order", () => {
  const r = modifiedGlickoHomeWin(1, 0, 0, 10, 10, 10, 10, 10, 0, 0, 0);
  assert.equal(r.ok, true);
  const expected = Math.exp(1) / (Math.exp(1) + 2);
  assert.ok(Math.abs(r.p - expected) < 1e-12);
});

console.log("TEST_COUNT", passed);
