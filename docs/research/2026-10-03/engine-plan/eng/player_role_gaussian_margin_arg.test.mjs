import assert from "node:assert/strict";
import { playerRoleGaussianMarginArg } from "./player_role_gaussian_margin_arg.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("eq 2.6 zero params recovers (T-tbar)/s", () => {
  const r = playerRoleGaussianMarginArg(2.0, 0, 1, 0, 1, 0, 0);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.arg - 2) < 1e-12);
  assert.equal(r.eq, "2.6");
});

check("eq 2.6 scale and shift", () => {
  const r = playerRoleGaussianMarginArg(1.0, 0, 1, 0.5, 2, 0, 0);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.arg - 0.25) < 1e-12);
});

check("eq 2.6 minutes exponent affects scale", () => {
  const r = playerRoleGaussianMarginArg(1.0, 0, 1, 0, 1, 0.1, 1);
  assert.equal(r.ok, true);
  const expected = 1 / Math.exp(-0.1);
  assert.ok(Math.abs(r.arg - expected) < 1e-10);
});

check("s non-positive fails closed", () => {
  const r = playerRoleGaussianMarginArg(1, 0, 0, 0, 1, 0, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "s_not_positive");
  assert.equal(r.arg, undefined);
});

check("sigma non-positive fails closed", () => {
  const r = playerRoleGaussianMarginArg(1, 0, 1, 0, -1, 0, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "sigma_not_positive");
});

check("non-finite input fails closed", () => {
  const r = playerRoleGaussianMarginArg(NaN, 0, 1, 0, 1, 0, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "T_v_not_finite");
});

console.log("TEST_COUNT", passed);
