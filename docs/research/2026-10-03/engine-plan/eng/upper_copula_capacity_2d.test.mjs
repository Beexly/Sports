import assert from "node:assert/strict";
import { upperCopulaCapacity2d } from "./upper_copula_capacity_2d.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("convex 2d equals min projection", () => {
  const r = upperCopulaCapacity2d(0.7, 0.4);
  assert.equal(r.ok, true);
  assert.equal(r.capacity, 0.4);
  assert.equal(r.eq, "upper-copula-capacity-2d-convex");
});

check("equal projections returns the value", () => {
  const r = upperCopulaCapacity2d(0.5, 0.5);
  assert.equal(r.ok, true);
  assert.equal(r.capacity, 0.5);
});

check("zero projection is zero", () => {
  const r = upperCopulaCapacity2d(0, 0.8);
  assert.equal(r.ok, true);
  assert.equal(r.capacity, 0);
});

check("proj1 outside fails closed", () => {
  const r = upperCopulaCapacity2d(1.1, 0.5);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "proj1_outside_unit_interval");
  assert.equal(r.capacity, undefined);
});

check("non-finite proj2 fails closed", () => {
  const r = upperCopulaCapacity2d(0.3, Number.NaN);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "proj2_outside_unit_interval");
});

check("negative fails closed", () => {
  const r = upperCopulaCapacity2d(-0.1, 0.2);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "proj1_outside_unit_interval");
});

console.log("TEST_COUNT", passed);
