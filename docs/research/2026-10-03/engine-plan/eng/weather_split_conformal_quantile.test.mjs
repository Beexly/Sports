import assert from "node:assert/strict";
import { weatherSplitConformalQuantile } from "./weather_split_conformal_quantile.mjs";

let passed = 0;
function check(name, fn) {
  fn();
  passed += 1;
  console.log("ok", name);
}

check("standard quantile matches printed definition", () => {
  const res = [1, 2, 3, 4, 5];
  const r = weatherSplitConformalQuantile(res, 0.2);
  // m=5, (5+1)*(0.8)=4.8, ceil=5, 5th smallest = 5
  assert.equal(r.ok, true);
  assert.equal(r.quantile, 5);
  assert.equal(r.rank, 5);
});

check("alpha 0.1 on small set", () => {
  const res = [0.5, 1.5, 2.5, 3.5];
  const r = weatherSplitConformalQuantile(res, 0.1);
  // m=4, (4+1)*0.9=4.5, ceil=5 > m => infinity
  assert.equal(r.ok, true);
  assert.equal(r.quantile, Infinity);
  assert.equal(r.rank, 5);
});

check("empty fails closed", () => {
  const r = weatherSplitConformalQuantile([], 0.1);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "empty_or_non_array_residuals");
});

check("invalid alpha fails closed", () => {
  assert.equal(weatherSplitConformalQuantile([1], 0).ok, false);
  assert.equal(weatherSplitConformalQuantile([1], 1).ok, false);
  assert.equal(weatherSplitConformalQuantile([1], -0.1).ok, false);
  assert.equal(weatherSplitConformalQuantile([1], NaN).ok, false);
});

check("negative residual fails closed", () => {
  const r = weatherSplitConformalQuantile([1, -0.5, 2], 0.2);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_residual");
});

check("non-finite residual fails closed", () => {
  const r = weatherSplitConformalQuantile([1, Infinity, 2], 0.2);
  assert.equal(r.ok, false);
  assert.equal(r.reason, "invalid_residual");
});

console.log("passed", passed);
