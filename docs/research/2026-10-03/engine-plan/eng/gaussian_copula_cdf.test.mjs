import assert from "node:assert/strict";
import { gaussianCopulaCdf } from "./gaussian_copula_cdf.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("eq 2 independence rho=0 is product", () => {
  const r = gaussianCopulaCdf(0.3, 0.7, 0);
  assert.equal(r.ok, true);
  assert.ok(Math.abs(r.c - 0.21) < 1e-12);
  assert.equal(r.eq, "2");
});

check("u outside (0,1) fails closed", () => {
  const r = gaussianCopulaCdf(0, 0.5, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "u_outside_open_unit_interval");
});

check("rho outside (-1,1) fails closed", () => {
  const r = gaussianCopulaCdf(0.4, 0.6, 1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "rho_outside_open_interval");
});

check("non-finite v fails closed", () => {
  const r = gaussianCopulaCdf(0.4, Number.NaN, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "v_outside_open_unit_interval");
});

check("nonzero rho fails closed", () => {
  const r = gaussianCopulaCdf(0.4, 0.6, 0.5);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "nonzero_rho_not_implemented");
});

console.log("TEST_COUNT", passed);
