import assert from "node:assert/strict";
import { galambosCopulaCdf } from "./galambos_copula_cdf.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("eq 9 independence limit as alpha -> 0+ approaches uv", () => {
  const r = galambosCopulaCdf(0.5, 0.4, 0.1);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.c - 0.2) < 0.05);
});

check("eq 9 upper corner is 1", () => {
  const r = galambosCopulaCdf(1, 1, 1.5);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.c - 1) < 1e-12);
});

check("eq 9 printed form at alpha=1", () => {
  const u = Math.exp(-1);
  const v = Math.exp(-1);
  const r = galambosCopulaCdf(u, v, 1);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.c - Math.exp(-1.5)) < 1e-12);
});

check("u outside (0,1] fails closed", () => {
  const r = galambosCopulaCdf(0, 0.5, 1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "u_outside_unit_interval");
});

check("alpha <= 0 fails closed", () => {
  const r = galambosCopulaCdf(0.4, 0.6, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "alpha_not_positive");
});

check("v outside fails closed", () => {
  const r = galambosCopulaCdf(0.4, 1.1, 1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "v_outside_unit_interval");
});

check("non-finite alpha fails closed", () => {
  const r = galambosCopulaCdf(0.4, 0.6, Number.NaN);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "alpha_not_positive");
});

console.log("TEST_COUNT", passed);
