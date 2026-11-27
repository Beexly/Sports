import assert from "node:assert/strict";
import { gaussianCopulaCdf } from "./gaussian_copula_cdf.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("eq 2 rho=0 recovers independence", () => {
  const r = gaussianCopulaCdf(0.3, 0.4, 0);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.c - 0.12) < 1e-12);
  assert.equal(r.eq, "2");
});

check("eq 2 upper open corner approaches 1", () => {
  const r = gaussianCopulaCdf(0.999, 0.999, 0);
  assert.equal(r.ok, true);
  assert.ok(r.c > 0.99);
});

check("u outside fails closed", () => {
  const r = gaussianCopulaCdf(0, 0.5, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "u_outside_open_unit_interval");
  assert.equal(r.c, undefined);
});

check("rho outside fails closed", () => {
  const r = gaussianCopulaCdf(0.5, 0.5, 1.1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "rho_outside_correlation_range");
});

check("non-zero rho fails closed pending bivariate implementation", () => {
  const r = gaussianCopulaCdf(0.5, 0.5, 0.5);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "bivariate_normal_cdf_not_implemented");
  assert.equal(r.eq, "2");
});

console.log("TEST_COUNT", passed);
