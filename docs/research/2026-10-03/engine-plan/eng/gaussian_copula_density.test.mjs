import assert from "node:assert/strict";
import { gaussianCopulaDensity } from "./gaussian_copula_density.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("independence density is 1", () => {
  const r = gaussianCopulaDensity(0.3, 0.7, 0);
  assert.equal(r.ok, true);
  assert.equal(r.c, 1);
  assert.equal(r.eq, "gaussian_density");
});

check("u outside fails closed", () => {
  const r = gaussianCopulaDensity(0, 0.5, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "u_outside_open_unit_interval");
});

check("v outside fails closed", () => {
  const r = gaussianCopulaDensity(0.5, 1.1, 0);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "v_outside_open_unit_interval");
});

check("rho outside fails closed", () => {
  const r = gaussianCopulaDensity(0.5, 0.5, 1.5);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "rho_outside_correlation_range");
});

check("non-zero rho fails closed", () => {
  const r = gaussianCopulaDensity(0.5, 0.5, 0.3);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "mvn_density_not_implemented");
});

console.log("tests_passed", passed);
